;; Printer for game values.
;;
;; `value->string` with write? = #t produces text the game reader reads
;; back as an equal datum (for pure data). With write? = #f it prints
;; strings and characters raw, as `display` does.
;;
;; The printer is iterative, with an explicit stack, so that printing a
;; deeply nested value can never exhaust the host's stack.

(define-library (metanomicon printer)
  (import (scheme base) (scheme char) (scheme write)
          (metanomicon values) (metanomicon reader))
  (export value->string write-value display-value)
  (begin
    (define (write-value v) (value->string v #t))
    (define (display-value v) (value->string v #f))

    (define abbreviations
      '((quote . "'") (quasiquote . "`") (unquote . ",")
        (unquote-splicing . ",@")))

    (define char-names
      '((#\space . "space") (#\newline . "newline") (#\tab . "tab")
        (#\return . "return") (#\null . "null") (#\alarm . "alarm")
        (#\backspace . "backspace") (#\delete . "delete")
        (#\escape . "escape")))

    (define (hex n) (number->string n 16))

    (define (string-literal s)
      (let ((out (open-output-string)))
        (write-char #\" out)
        (string-for-each
         (lambda (c)
           (case c
             ((#\") (write-string "\\\"" out))
             ((#\\) (write-string "\\\\" out))
             ;; newlines stay literal, so multi-line rule source in a
             ;; saved state reads as code
             ((#\newline) (write-char #\newline out))
             ((#\tab) (write-string "\\t" out))
             ((#\return) (write-string "\\r" out))
             (else
              (if (< (char->integer c) 32)
                  (begin (write-string "\\x" out)
                         (write-string (hex (char->integer c)) out)
                         (write-string ";" out))
                  (write-char c out)))))
         s)
        (write-char #\" out)
        (get-output-string out)))

    (define (symbol-text sym)
      (if (symbol-needs-bars? sym)
          (let ((out (open-output-string)))
            (write-char #\| out)
            (string-for-each
             (lambda (c)
               (cond ((char=? c #\|) (write-string "\\|" out))
                     ((char=? c #\\) (write-string "\\\\" out))
                     ((char=? c #\newline) (write-string "\\n" out))
                     (else (write-char c out))))
             (symbol->string sym))
            (write-char #\| out)
            (get-output-string out))
          (symbol->string sym)))

    (define (char-text c)
      (cond ((assv c char-names) => (lambda (p) (string-append "#\\" (cdr p))))
            ((< (char->integer c) 33)
             (string-append "#\\x" (hex (char->integer c))))
            (else (string-append "#\\" (string c)))))

    (define (atom-text v write?)
      (cond ((boolean? v) (if v "#t" "#f"))
            ((number? v) (number->string v))
            ((symbol? v) (if write? (symbol-text v) (symbol->string v)))
            ((string? v) (if write? (string-literal v) v))
            ((char? v) (if write? (char-text v) (string v)))
            ((null? v) "()")
            ((closure? v)
             (let ((name (closure-name v)))
               (if name
                   (string-append "#<procedure " (symbol->string name) ">")
                   "#<procedure>")))
            ((primitive? v)
             (string-append "#<primitive " (symbol->string (primitive-name v)) ">"))
            ((kont? v) "#<continuation>")
            ((macro? v) "#<macro>")
            ((unspecified? v) "#<unspecified>")
            ((unassigned? v) "#<unassigned>")
            (else "#<host-object>")))

    ;; Is v a two-element list headed by an abbreviation symbol?
    (define (abbreviation v)
      (and (pair? v)
           (symbol? (car v))
           (pair? (cdr v))
           (null? (cddr v))
           (assq (car v) abbreviations)))

    ;; The stack holds work items: either (text . "string") or
    ;; (value . v). Pushing in reverse order gives left-to-right output.
    (define (value->string v write?)
      (let ((out (open-output-string)))
        (let loop ((stack (list (cons 'value v))))
          (if (pair? stack)
              (let ((item (car stack)) (stack (cdr stack)))
                (if (eq? (car item) 'text)
                    (begin (write-string (cdr item) out) (loop stack))
                    (let ((x (cdr item)))
                      (cond
                       ((abbreviation x)
                        => (lambda (a)
                             (write-string (cdr a) out)
                             (loop (cons (cons 'value (cadr x)) stack))))
                       ((pair? x)
                        (write-string "(" out)
                        (loop (push-list x stack)))
                       ((vector? x)
                        (write-string "#(" out)
                        (loop (push-list (vector->list x) stack)))
                       (else
                        (write-string (atom-text x write?) out)
                        (loop stack))))))))
        (get-output-string out)))

    ;; Push the elements of a (possibly dotted, possibly empty) list,
    ;; separated by spaces and followed by ")".
    (define (push-list lst stack)
      (let collect ((xs lst) (rev '()))
        (if (pair? xs)
            (collect (cdr xs) (cons (car xs) rev))
            ;; rev holds the elements in reverse; xs is the tail.
            (let ((stack (cons (cons 'text ")") stack)))
              (let ((stack (if (null? xs)
                               stack
                               (cons (cons 'text " . ")
                                     (cons (cons 'value xs) stack)))))
                (let push ((rev rev) (stack stack) (first? #t))
                  (if (null? rev)
                      stack
                      (let ((item (cons 'value (car rev))))
                        (push (cdr rev)
                              (if first?
                                  (cons item stack)
                                  (cons item (cons (cons 'text " ") stack)))
                              #f)))))))))))
