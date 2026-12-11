;; Reader for game-language source held in strings.
;;
;; The game language has its own reader rather than the host's `read`,
;; so that what counts as valid source is part of the fixed level and
;; never depends on host extensions. Notably it accepts only exact
;; numbers and has no datum labels, so it can never build cyclic data.
;;
;; Nesting is limited to max-depth so that reading never exhausts the
;; host's stack.
;;
;; Errors are raised as signals of kind `read-error`, or `incomplete`
;; when the input ends in the middle of a datum (the REPL uses that to
;; ask for another line).

(define-library (metanomicon reader)
  (import (scheme base) (scheme char) (metanomicon values))
  (export read-all-from-string read-one-from-string max-depth
          symbol-needs-bars?)
  (begin
    (define max-depth 1000)

    (define (read-all-from-string s)
      (let ((r (make-reader s)))
        (let loop ((acc '()))
          (let ((d (r 'next)))
            (if (eof-object? d)
                (reverse acc)
                (loop (cons d acc)))))))

    ;; The first datum in s; an error if there is none or more than one.
    (define (read-one-from-string s)
      (let ((ds (read-all-from-string s)))
        (cond ((null? ds) (fail "no datum in string" '()))
              ((pair? (cdr ds)) (fail "more than one datum in string" '()))
              (else (car ds)))))

    (define (fail msg irritants)
      (raise (make-signal 'read-error msg irritants)))

    (define (incomplete)
      (raise (make-signal 'incomplete "unexpected end of input" '())))

    (define (delimiter? c)
      (or (char-whitespace? c)
          (memv c '(#\( #\) #\" #\; #\'  #\` #\,))))

    ;; Does this symbol need |bars| to read back as itself?
    (define (symbol-needs-bars? sym)
      (let* ((s (symbol->string sym))
             (n (string-length s)))
        (or (= n 0)
            (string=? s ".")
            (let ((c (string-ref s 0)))
              (or (char=? c #\#) (char=? c #\|)))
            (string->number s)
            (let loop ((i 0))
              (and (< i n)
                   (let ((c (string-ref s i)))
                     (or (delimiter? c) (char=? c #\|) (char=? c #\\)
                         (loop (+ i 1)))))))))

    (define named-chars
      '(("space" . #\space) ("newline" . #\newline) ("tab" . #\tab)
        ("return" . #\return) ("nul" . #\null) ("null" . #\null)
        ("alarm" . #\alarm) ("backspace" . #\backspace)
        ("delete" . #\delete) ("escape" . #\escape)))

    (define (make-reader s)
      (define n (string-length s))
      (define i 0)

      (define (peek) (if (< i n) (string-ref s i) #f))
      (define (next!) (let ((c (string-ref s i))) (set! i (+ i 1)) c))

      (define (skip-line!)
        (let loop ()
          (let ((c (peek)))
            (cond ((not c) #t)
                  ((char=? c #\newline) (next!))
                  (else (next!) (loop))))))

      (define (skip-block!)             ; after #| ; nests
        (let loop ((level 1))
          (let ((c (peek)))
            (cond ((not c) (incomplete))
                  ((and (char=? c #\|) (< (+ i 1) n)
                        (char=? (string-ref s (+ i 1)) #\#))
                   (set! i (+ i 2))
                   (if (> level 1) (loop (- level 1))))
                  ((and (char=? c #\#) (< (+ i 1) n)
                        (char=? (string-ref s (+ i 1)) #\|))
                   (set! i (+ i 2))
                   (loop (+ level 1)))
                  (else (next!) (loop level))))))

      ;; Skip whitespace and comments. #; is handled in read-datum.
      (define (skip-atmosphere!)
        (let loop ()
          (let ((c (peek)))
            (cond ((not c) #t)
                  ((char-whitespace? c) (next!) (loop))
                  ((char=? c #\;) (skip-line!) (loop))
                  ((and (char=? c #\#) (< (+ i 1) n)
                        (char=? (string-ref s (+ i 1)) #\|))
                   (set! i (+ i 2)) (skip-block!) (loop))
                  (else #t)))))

      (define (read-token)
        (let ((start i))
          (let loop ()
            (let ((c (peek)))
              (if (and c (not (delimiter? c)))
                  (begin (next!) (loop))
                  (substring s start i))))))

      (define (parse-atom tok)
        (let ((num (string->number tok)))
          (cond ((and num (exact? num) (> (string-length tok) 1200))
                 (fail "number too large" '()))
                ((and num (exact? num)) num)
                (num (fail "inexact numbers are not part of the game language"
                           (list tok)))
                (else (string->symbol tok)))))

      (define (read-string-literal)   ; after the opening quote
        (let loop ((acc '()))
          (let ((c (peek)))
            (cond ((not c) (incomplete))
                  ((char=? c #\") (next!) (list->string (reverse acc)))
                  ((char=? c #\\)
                   (next!)
                   (let ((e (peek)))
                     (if (not e) (incomplete))
                     (next!)
                     (case e
                       ((#\n) (loop (cons #\newline acc)))
                       ((#\t) (loop (cons #\tab acc)))
                       ((#\r) (loop (cons #\return acc)))
                       ((#\a) (loop (cons #\alarm acc)))
                       ((#\0) (loop (cons #\null acc)))
                       ((#\\ #\" #\|) (loop (cons e acc)))
                       ((#\x) (loop (cons (read-hex-escape) acc)))
                       (else (fail "unknown string escape" (list e))))))
                  (else (next!) (loop (cons c acc)))))))

      (define (read-hex-escape)       ; after \x, up to ;
        (let loop ((acc '()))
          (let ((c (peek)))
            (cond ((not c) (incomplete))
                  ((char=? c #\;)
                   (next!)
                   (let ((v (string->number (list->string (reverse acc)) 16)))
                     (if (and v (exact-integer? v) (<= 0 v #x10FFFF))
                         (integer->char v)
                         (fail "bad hex escape" '()))))
                  (else (next!) (loop (cons c acc)))))))

      (define (read-bar-symbol)       ; after the opening |
        (let loop ((acc '()))
          (let ((c (peek)))
            (cond ((not c) (incomplete))
                  ((char=? c #\|) (next!) (string->symbol (list->string (reverse acc))))
                  ((char=? c #\\)
                   (next!)
                   (let ((e (peek)))
                     (if (not e) (incomplete))
                     (next!)
                     (case e
                       ((#\x) (loop (cons (read-hex-escape) acc)))
                       ((#\n) (loop (cons #\newline acc)))
                       ((#\t) (loop (cons #\tab acc)))
                       (else (loop (cons e acc))))))
                  (else (next!) (loop (cons c acc)))))))

      (define (read-char-literal)     ; after #\
        (if (not (peek)) (incomplete))
        (let* ((first (next!))
               (rest (read-token))
               (name (string-append (string first) rest)))
          (cond ((= (string-length name) 1) first)
                ((assoc name named-chars) => cdr)
                ((and (char=? first #\x) (> (string-length rest) 0)
                      (string->number rest 16))
                 => (lambda (v)
                      (if (and (exact-integer? v) (<= 0 v #x10FFFF))
                          (integer->char v)
                          (fail "bad character" (list name)))))
                (else (fail "unknown character name" (list name))))))

      (define (read-hash depth)       ; after #
        (let ((c (peek)))
          (cond ((not c) (incomplete))
                ((char=? c #\() (next!) (list->vector (read-list-tail depth #f)))
                ((char=? c #\\) (next!) (read-char-literal))
                ((char=? c #\;) (next!) (read-datum depth) (read-datum depth))
                (else
                 (let ((tok (read-token)))
                   (cond ((member tok '("t" "true")) #t)
                         ((member tok '("f" "false")) #f)
                         (else (fail "unknown # syntax"
                                     (list (string-append "#" tok))))))))))

      ;; Elements up to the closing paren; dotted? allows a . tail.
      (define (read-list-tail depth dotted?)
        (if (> depth max-depth) (fail "nesting too deep" '()))
        (let loop ((acc '()))
          (skip-atmosphere!)
          (let ((c (peek)))
            (cond ((not c) (incomplete))
                  ((char=? c #\)) (next!) (reverse acc))
                  ((and dotted? (char=? c #\.) (pair? acc)
                        (let ((j (+ i 1)))
                          (or (>= j n) (delimiter? (string-ref s j)))))
                   (next!)
                   (let ((tail (read-datum depth)))
                     (skip-atmosphere!)
                     (let ((c2 (peek)))
                       (cond ((not c2) (incomplete))
                             ((char=? c2 #\))
                              (next!)
                              (let build ((xs acc) (result tail))
                                (if (null? xs)
                                    result
                                    (build (cdr xs) (cons (car xs) result)))))
                             (else (fail "expected ) after dotted tail" '()))))))
                  (else
                   (let ((d (read-datum depth)))
                     (if (eof-object? d) (incomplete))
                     (loop (cons d acc))))))))

      ;; Returns a datum, or an eof object at the end of the input.
      (define (read-datum depth)
        (skip-atmosphere!)
        (let ((c (peek)))
          (cond ((not c) (eof-object))
                ((char=? c #\() (next!) (read-list-tail (+ depth 1) #t))
                ((char=? c #\)) (next!) (fail "unexpected )" '()))
                ((char=? c #\') (next!) (read-abbrev 'quote depth))
                ((char=? c #\`) (next!) (read-abbrev 'quasiquote depth))
                ((char=? c #\,)
                 (next!)
                 (if (eqv? (peek) #\@)
                     (begin (next!) (read-abbrev 'unquote-splicing depth))
                     (read-abbrev 'unquote depth)))
                ((char=? c #\") (next!) (read-string-literal))
                ((char=? c #\#) (next!) (read-hash (+ depth 1)))
                ((char=? c #\|) (next!) (read-bar-symbol))
                (else
                 (let ((tok (read-token)))
                   (if (string=? tok ".")
                       (fail "unexpected ." '())
                       (parse-atom tok)))))))

      (define (read-abbrev sym depth)
        (if (> depth max-depth) (fail "nesting too deep" '()))
        (let ((d (read-datum (+ depth 1))))
          (if (eof-object? d) (incomplete))
          (list sym d)))

      (lambda (msg)
        (case msg
          ((next) (read-datum 0)))))))
