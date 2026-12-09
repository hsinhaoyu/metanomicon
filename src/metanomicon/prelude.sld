;; The standard environment: the kernel's primitives plus the prelude.
;;
;; The prelude is game-language source (prelude/prelude.scm). In Phase 1
;; it is read from disk; in the game it is copied into the state, so
;; laws can amend it.

(define-library (metanomicon prelude)
  (import (scheme base) (scheme file) (scheme process-context)
          (metanomicon kernel))
  (export prelude-source make-standard-env read-text-file metanomicon-home)
  (begin
    (define (metanomicon-home)
      (or (get-environment-variable "METANOMICON_HOME") "."))

    (define (read-text-file path)
      (call-with-input-file path
        (lambda (port)
          (let ((out (open-output-string)))
            (let loop ()
              (let ((s (read-string 4096 port)))
                (if (eof-object? s)
                    (get-output-string out)
                    (begin (write-string s out) (loop)))))))))

    (define prelude-cache #f)

    (define (prelude-source)
      (if (not prelude-cache)
          (set! prelude-cache
                (read-text-file (string-append (metanomicon-home)
                                               "/prelude/prelude.scm"))))
      prelude-cache)

    (define (make-standard-env)
      (let* ((env (make-kernel-env))
             (r (kernel-load-source (prelude-source) env
                                    default-fuel default-memory)))
        (if (eq? (car r) 'ok)
            env
            (error "the prelude failed to load" r))))))
