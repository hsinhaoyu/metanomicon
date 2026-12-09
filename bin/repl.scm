;; A REPL for the game language.
;; Run: make repl   (or: chibi-scheme -I src bin/repl.scm)
;;
;; Commands:
;;   ,fuel N     set the fuel budget per input
;;   ,memory N   set the memory budget per input
;;   ,quit       leave

(import (scheme base) (scheme write) (scheme read) (scheme cxr)
        (metanomicon values) (metanomicon reader) (metanomicon printer)
        (metanomicon kernel) (metanomicon prelude))

(define fuel default-fuel)
(define memory default-memory)
(define env (make-standard-env))

(define (prompt continuing?)
  (display (if continuing? "...  " "mn> "))
  (flush-output-port))

;; Is the text a complete sequence of data (or broken beyond repair)?
(define (complete? text)
  (guard (e ((and (signal? e) (eq? (signal-kind e) 'incomplete)) #f)
            (#t #t))
    (read-all-from-string text)
    #t))

(define (starts-with? s prefix)
  (and (>= (string-length s) (string-length prefix))
       (string=? (substring s 0 (string-length prefix)) prefix)))

(define (command line)
  (let ((parts (read-all-from-string (substring line 1 (string-length line)))))
    (cond ((null? parts) #t)
          ((eq? (car parts) 'quit) #f)
          ((and (eq? (car parts) 'fuel) (pair? (cdr parts)))
           (set! fuel (cadr parts)) #t)
          ((and (eq? (car parts) 'memory) (pair? (cdr parts)))
           (set! memory (cadr parts)) #t)
          (else (display "commands: ,fuel N  ,memory N  ,quit") (newline) #t))))

(define (show result)
  (case (car result)
    ((ok)
     (let ((v (cadr result)))
       (if (not (unspecified? v))
           (begin (display (write-value v)) (newline))))
     (display ";; fuel ") (display (- fuel (caddr result)))
     (newline))
    ((error)
     (display ";; error: ") (display (cadr result))
     (for-each (lambda (x) (display " ") (display (write-value x)))
               (caddr result))
     (newline))
    (else (display ";; ") (display (car result)) (newline))))

(display "Metanomicon game language. ,quit to leave.") (newline)
(let loop ((text "") (continuing? #f))
  (prompt continuing?)
  (let ((line (read-line)))
    (cond ((eof-object? line) (newline))
          ((and (not continuing?) (starts-with? line ","))
           (if (command line) (loop "" #f)))
          (else
           (let ((text (string-append text line "\n")))
             (if (complete? text)
                 (begin (show (kernel-load-source text env fuel memory))
                        (loop "" #f))
                 (loop text #t)))))))
