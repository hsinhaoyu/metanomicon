;; Pretty printer for code and data, used by the host only.
;;
;; The host stores enacted rule source pretty-printed, and writes state
;; files with it, so saved games stay readable and diff well. Game code
;; cannot call it. The output reads back as the same datum. Nesting
;; beyond max-pretty-depth is written flat, so the host's recursion
;; here stays shallow.

(define-library (metanomicon pretty)
  (import (scheme base) (scheme cxr) (metanomicon printer))
  (export pretty-string)
  (begin
    (define max-pretty-depth 200)

    ;; Forms whose first `header` arguments stay on the first line and
    ;; whose remaining arguments form an indented body.
    (define body-forms
      '((define . 1) (define-macro . 1) (lambda . 1) (let . 1) (let* . 1)
        (letrec . 1) (letrec* . 1) (when . 1) (unless . 1) (case . 1)
        (begin . 0) (cond . 0) (bill . 0)))

    (define (proper-length x)
      (let loop ((x x) (n 0))
        (cond ((null? x) n)
              ((pair? x) (loop (cdr x) (+ n 1)))
              (else #f))))

    (define (abbreviation? v)
      (and (pair? v)
           (memq (car v) '(quote quasiquote unquote unquote-splicing))
           (pair? (cdr v))
           (null? (cddr v))))

    (define (abbreviation-prefix sym)
      (case sym
        ((quote) "'") ((quasiquote) "`") ((unquote) ",")
        (else ",@")))

    (define (newline-indent col out)
      (newline out)
      (let loop ((i 0))
        (if (< i col) (begin (write-char #\space out) (loop (+ i 1))))))

    (define (pretty-string v width)
      (let ((out (open-output-string)))
        (pp v 0 0 width out)
        (get-output-string out)))

    (define (pp v col depth width out)
      (let ((flat (write-value v)))
        (cond
         ((or (<= (+ col (string-length flat)) width)
              (not (pair? v))
              (> depth max-pretty-depth)
              (not (proper-length v)))
          (write-string flat out))
         ((abbreviation? v)
          (let ((p (abbreviation-prefix (car v))))
            (write-string p out)
            (pp (cadr v) (+ col (string-length p)) (+ depth 1) width out)))
         ((and (symbol? (car v)) (assq (car v) body-forms)
               (> (proper-length v) 1))
          (pp-body v col depth width out))
         ((symbol? (car v))
          (pp-call v col depth width out))
         (else
          (pp-column v col depth width out)))))

    ;; (head header... \n  body...)
    (define (pp-body v col depth width out)
      (let* ((head (write-value (car v)))
             (header (cdr (assq (car v) body-forms)))
             ;; named let keeps its name and bindings on the first line
             (header (if (and (eq? (car v) 'let) (pair? (cdr v)) (symbol? (cadr v)))
                         2
                         header)))
        (write-string "(" out)
        (write-string head out)
        (let loop ((xs (cdr v))
                   (i 0)
                   (c (+ col 1 (string-length head))))
          (cond ((null? xs) (write-string ")" out))
                ((< i header)
                 (write-string " " out)
                 (pp (car xs) (+ c 1) (+ depth 1) width out)
                 (loop (cdr xs) (+ i 1) (+ c 1 (string-length (write-value (car xs))))))
                (else
                 (newline-indent (+ col 2) out)
                 (pp (car xs) (+ col 2) (+ depth 1) width out)
                 (loop (cdr xs) (+ i 1) c))))))

    ;; (head arg1
    ;;       arg2 ...)   or, with a long head, args indented by 2.
    (define (pp-call v col depth width out)
      (let* ((head (write-value (car v)))
             (aligned? (<= (string-length head) 12))
             (arg-col (if aligned? (+ col 2 (string-length head)) (+ col 2))))
        (write-string "(" out)
        (write-string head out)
        (let loop ((xs (cdr v)) (first? #t))
          (cond ((null? xs) (write-string ")" out))
                (else
                 (if (and first? aligned?)
                     (write-string " " out)
                     (newline-indent arg-col out))
                 (pp (car xs) arg-col (+ depth 1) width out)
                 (loop (cdr xs) #f))))))

    ;; (elem1
    ;;  elem2 ...)
    (define (pp-column v col depth width out)
      (write-string "(" out)
      (let loop ((xs v) (first? #t))
        (cond ((null? xs) (write-string ")" out))
              (else
               (if (not first?) (newline-indent (+ col 1) out))
               (pp (car xs) (+ col 1) (+ depth 1) width out)
               (loop (cdr xs) #f)))))))
