;; The kernel evaluator: the game's inviolate level.
;;
;; A small Scheme interpreter written in continuation-passing style.
;; Every game-level step is a host tail call, so game recursion depth,
;; call/cc and proper tail calls cost nothing on the host's stack.
;;
;; Budgets: every evaluation step and every procedure call costs one
;; unit of fuel. Memory counts the data a program builds (pairs,
;; closures, new bindings, strings, vectors, symbols), plus the live
;; depth of pending continuations: deep non-tail recursion runs out of
;; memory, tail-recursive loops do not. Budgets are set
;; per call to kernel-eval. Running out stops the evaluation with an
;; out-of-fuel or out-of-memory result. Both are counted
;; deterministically, so the same program with the same budgets always
;; stops at the same place.
;;
;; Host safety rules followed throughout this file:
;;  - No host recursion over data whose size the game controls; every
;;    walk over game data is an explicit loop.
;;  - No host `apply`, `equal?` or `write` on game data (Chibi's are
;;    unsafe on very long lists).
;;  - Game data is immutable (no set-car!, vector-set!, string-set!),
;;    so no cyclic data can ever exist.
;;  - Numbers are exact and bounded in size.

(define-library (metanomicon kernel)
  (import (scheme base) (scheme char) (scheme cxr) (srfi 69)
          (metanomicon values) (metanomicon reader) (metanomicon printer))
  (export make-kernel-env kernel-eval kernel-load-source kernel-define!
          kernel-lookup special-form-names primitive-names
          default-fuel default-memory)
  (begin
    (define default-fuel 5000000)
    (define default-memory 2000000)

    ;; ------------------------------------------------------------------
    ;; Budgets

    (define fuel 0)
    (define memory 0)

    (define out-of-fuel (make-signal 'out-of-fuel "out of fuel" '()))
    (define out-of-memory (make-signal 'out-of-memory "out of memory" '()))

    (define (tick!)
      (set! fuel (- fuel 1))
      (if (< fuel 0) (raise out-of-fuel)))

    (define (spend! n)
      (set! fuel (- fuel n))
      (if (< fuel 0) (raise out-of-fuel)))

    (define (alloc! n)
      (set! memory (- memory n))
      (if (< memory (* frame-cost kont-depth)) (raise out-of-memory)))

    ;; Live continuation frames. Every non-tail evaluation creates its
    ;; continuation with `kont`, which counts one frame while the
    ;; continuation is pending; invoking it restores the depth at which
    ;; it was made (so escapes through call/cc account correctly). Tail
    ;; calls create no frame. Live frames are charged frame-cost memory
    ;; units each, against what data allocation has left of the budget.
    (define kont-depth 0)
    (define frame-cost 4)

    (define-syntax kont
      (syntax-rules ()
        ((_ (v) body ...)
         (let ((d kont-depth))
           (set! kont-depth (+ d 1))
           (if (> (* frame-cost kont-depth) memory) (raise out-of-memory))
           (lambda (v) (set! kont-depth d) body ...)))))

    (define (kerror message . irritants)
      (raise (make-signal 'error message irritants)))

    (define (bad-syntax form what)
      (kerror (string-append "bad syntax in " what) form))

    ;; ------------------------------------------------------------------
    ;; Environments
    ;;
    ;; An environment is a chain of local frames, (bindings . parent),
    ;; where bindings is an alist of mutable (symbol . value) pairs,
    ;; ending in the global frame: a hash table from symbol to the same
    ;; kind of (symbol . value) pair. The table is only ever looked up,
    ;; never iterated, so it cannot make evaluation order-dependent.

    (define (lookup sym env)
      (let loop ((e env))
        (if (pair? e)
            (or (assq sym (car e)) (loop (cdr e)))
            (hash-table-ref/default e sym #f))))

    (define (env-define! env sym val)
      (if (pair? env)
          (let ((b (assq sym (car env))))
            (if b
                (set-cdr! b val)
                (set-car! env (cons (cons sym val) (car env)))))
          (let ((b (hash-table-ref/default env sym #f)))
            (if b
                (set-cdr! b val)
                (hash-table-set! env sym (cons sym val))))))

    (define (binding-value b)
      (let ((v (cdr b)))
        (if (unassigned? v)
            (kerror "variable used before it was assigned" (car b))
            v)))

    (define (kernel-define! env sym val) (env-define! env sym val))

    (define (kernel-lookup env sym)
      (let ((b (lookup sym env))) (and b (cdr b))))

    ;; ------------------------------------------------------------------
    ;; Helpers on code (all iterative)

    ;; Length of a proper list, or #f.
    (define (form-length x)
      (let loop ((x x) (n 0))
        (cond ((null? x) n)
              ((pair? x) (loop (cdr x) (+ n 1)))
              (else #f))))

    (define (reverse-onto xs tail)
      (if (null? xs) tail (reverse-onto (cdr xs) (cons (car xs) tail))))

    (define (name-procedure! v name)
      (if (and (closure? v) (not (closure-name v)))
          (set-closure-name! v name)))

    (define (check-params params form)
      (let loop ((p params))
        (cond ((null? p) #t)
              ((symbol? p) #t)
              ((and (pair? p) (symbol? (car p))) (loop (cdr p)))
              (else (bad-syntax form "parameter list")))))

    (define (make-lambda params body env name form)
      (check-params params form)
      (let ((n (form-length body)))
        (if (not (and n (> n 0))) (bad-syntax form "body")))
      (alloc! 1)
      (make-closure params body env name))

    ;; bindings: ((name expr) ...) -> list of names, list of exprs
    (define (check-bindings bindings form)
      (let loop ((bs bindings))
        (cond ((null? bs) #t)
              ((and (pair? bs) (pair? (car bs)) (symbol? (caar bs))
                    (eqv? (form-length (car bs)) 2))
               (loop (cdr bs)))
              (else (bad-syntax form "bindings")))))

    (define (binding-names bindings)
      (let loop ((bs bindings) (acc '()))
        (if (null? bs) (reverse acc) (loop (cdr bs) (cons (caar bs) acc)))))

    (define (binding-exprs bindings)
      (let loop ((bs bindings) (acc '()))
        (if (null? bs) (reverse acc) (loop (cdr bs) (cons (cadar bs) acc)))))

    (define (zip-frame names vals)
      (let loop ((ns names) (vs vals) (acc '()))
        (if (null? ns) acc (loop (cdr ns) (cdr vs) (cons (cons (car ns) (car vs)) acc)))))

    ;; ------------------------------------------------------------------
    ;; The evaluator

    (define (ev x env k)
      (tick!)
      (cond ((symbol? x)
             (let ((b (lookup x env)))
               (if b
                   (let ((v (binding-value b)))
                     (if (macro? v)
                         (kerror "macro used as a value" x)
                         (k v)))
                   (kerror "unbound variable" x))))
            ((pair? x) (ev-combination x env k))
            ((null? x) (kerror "empty combination ()"))
            (else (k x))))

    ;; A symbol in operator position is, in order: a %-prefixed kernel
    ;; form (never shadowed), a binding in scope (procedure or macro), or
    ;; a kernel special form. So a law may define a macro called `cond`
    ;; and the kernel's own form stays reachable as `%cond`.
    (define (ev-combination x env k)
      (let ((op (car x)))
        (if (symbol? op)
            (let ((form (hash-table-ref/default kernel-forms op #f)))
              (if (and form (car form))
                  ((cdr form) x env k)
                  (let ((b (lookup op env)))
                    (cond (b
                           (let ((f (binding-value b)))
                             (if (macro? f)
                                 (expand-macro f x env k)
                                 (ev-operands (cdr x) env
                                              (kont (args) (app f args k))))))
                          (form ((cdr form) x env k))
                          (else (kerror "unbound variable" op))))))
            (begin
              (ev op env
                  (kont (f)
                    (ev-operands (cdr x) env
                                 (kont (args) (app f args k)))))))))

    ;; Evaluates operands left to right. Only one operand is pending at a
    ;; time, so a long argument list adds one frame, not one per operand.
    (define (ev-operands xs env k)
      (let loop ((xs xs) (acc '()))
        (cond ((null? xs) (k (reverse acc)))
              ((pair? xs)
               (ev (car xs) env (kont (v) (loop (cdr xs) (cons v acc)))))
              (else (kerror "improper argument list")))))

    (define (ev-seq body env k)
      (cond ((not (pair? body)) (kerror "malformed body" body))
            ((null? (cdr body)) (ev (car body) env k))
            (else
             (ev (car body) env (kont (ignored) (ev-seq (cdr body) env k))))))

    (define (app f args k)
      (tick!)
      (cond ((closure? f)
             (ev-seq (closure-body f) (bind-params f args) k))
            ((primitive? f)
             (check-arity f args)
             (if (primitive-cps? f)
                 ((primitive-proc f) args k)
                 (k ((primitive-proc f) args))))
            ((kont? f)
             (cond ((null? args) ((kont-k f) unspecified))
                   ((null? (cdr args)) ((kont-k f) (car args)))
                   (else (kerror "a continuation takes at most one argument"))))
            (else (kerror "not a procedure" f))))

    (define (check-arity f args)
      (let ((n (form-length args))
            (lo (primitive-min f))
            (hi (primitive-max f)))
        (if (or (< n lo) (and hi (> n hi)))
            (kerror (string-append "wrong number of arguments to "
                                   (symbol->string (primitive-name f)))
                    n))))

    (define (bind-params f args)
      (let loop ((ps (closure-params f)) (as args) (frame '()) (n 1))
        (cond ((null? ps)
               (if (null? as)
                   (cons frame (closure-env f))
                   (arity-error f args)))
              ((symbol? ps)
               (cons (cons (cons ps as) frame) (closure-env f)))
              ((null? as) (arity-error f args))
              (else
               (loop (cdr ps) (cdr as)
                     (cons (cons (car ps) (car as)) frame) (+ n 1))))))

    (define (arity-error f args)
      (kerror (string-append "wrong number of arguments to "
                             (write-value f))
              (form-length args)))

    (define (expand-macro m x env k)
      (if (not (form-length x)) (bad-syntax x "macro use"))
      (app (macro-proc m) (cdr x)
           (kont (expansion) (ev expansion env k))))

    ;; ------------------------------------------------------------------
    ;; Special forms. Each takes the whole form, the environment and the
    ;; continuation.

    (define (sf-quote x env k)
      (if (eqv? (form-length x) 2) (k (cadr x)) (bad-syntax x "quote")))

    (define (sf-if x env k)
      (let ((n (form-length x)))
        (if (not (memv n '(3 4))) (bad-syntax x "if"))
        (ev (cadr x) env
            (kont (c)
              (cond (c (ev (caddr x) env k))
                    ((= n 4) (ev (cadddr x) env k))
                    (else (k unspecified)))))))

    (define (sf-define x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 2))) (bad-syntax x "define"))
        (let ((target (cadr x)))
          (cond ((symbol? target)
                 (if (not (= n 3)) (bad-syntax x "define"))
                 (ev (caddr x) env
                     (kont (v)
                       (name-procedure! v target)
                       (alloc! 1)
                       (env-define! env target v)
                       (k unspecified))))
                ((and (pair? target) (symbol? (car target)))
                 (let ((f (make-lambda (cdr target) (cddr x) env (car target) x)))
                   (alloc! 1)
                   (env-define! env (car target) f)
                   (k unspecified)))
                (else (bad-syntax x "define"))))))

    (define (sf-define-macro x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "define-macro"))
        (let ((target (cadr x)))
          (cond ((and (pair? target) (symbol? (car target)))
                 (let ((f (make-lambda (cdr target) (cddr x) env (car target) x)))
                   (alloc! 1)
                   (env-define! env (car target) (make-macro f))
                   (k unspecified)))
                ((and (symbol? target) (= n 3))
                 (ev (caddr x) env
                     (kont (f)
                       (if (not (game-procedure? f))
                           (kerror "define-macro needs a procedure" f))
                       (name-procedure! f target)
                       (alloc! 1)
                       (env-define! env target (make-macro f))
                       (k unspecified))))
                (else (bad-syntax x "define-macro"))))))

    (define (sf-set! x env k)
      (if (not (and (eqv? (form-length x) 3) (symbol? (cadr x))))
          (bad-syntax x "set!"))
      (ev (caddr x) env
          (kont (v)
            (let ((b (lookup (cadr x) env)))
              (if b
                  (begin (set-cdr! b v) (k unspecified))
                  (kerror "set! of an unbound variable" (cadr x)))))))

    (define (sf-lambda x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "lambda"))
        (k (make-lambda (cadr x) (cddr x) env #f x))))

    (define (sf-begin x env k)
      (let ((n (form-length x)))
        (cond ((not n) (bad-syntax x "begin"))
              ((= n 1) (k unspecified))
              (else (ev-seq (cdr x) env k)))))

    (define (sf-let x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "let"))
        (if (symbol? (cadr x))
            (named-let x env k)
            (let ((bindings (cadr x)))
              (check-bindings bindings x)
              (let ((names (binding-names bindings)))
                (ev-operands (binding-exprs bindings) env
                             (kont (vals)
                               (ev-seq (cddr x)
                                       (cons (zip-frame names vals) env)
                                       k))))))))

    (define (named-let x env k)
      (if (< (form-length x) 4) (bad-syntax x "named let"))
      (let ((name (cadr x)) (bindings (caddr x)))
        (check-bindings bindings x)
        (ev-operands (binding-exprs bindings) env
                     (kont (vals)
                       (let* ((frame (cons '() env))
                              (f (make-lambda (binding-names bindings)
                                              (cdddr x) frame name x)))
                         (env-define! frame name f)
                         (app f vals k))))))

    (define (sf-let* x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "let*"))
        (check-bindings (cadr x) x)
        (let loop ((bs (cadr x)) (env env))
          (if (null? bs)
              (begin (ev-seq (cddr x) (cons '() env) k))
              (begin
                (ev (cadar bs) env
                    (kont (v)
                      (loop (cdr bs) (cons (list (cons (caar bs) v)) env)))))))))

    ;; letrec and letrec* both get letrec* semantics: initialisers run in
    ;; order, each in a frame where all the names are visible.
    (define (sf-letrec x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "letrec"))
        (check-bindings (cadr x) x)
        (let ((names (binding-names (cadr x))))
          (let ((frame (cons (let loop ((ns names) (acc '()))
                               (if (null? ns)
                                   acc
                                   (loop (cdr ns) (cons (cons (car ns) unassigned) acc))))
                             env)))
            (let loop ((bs (cadr x)))
              (if (null? bs)
                  (ev-seq (cddr x) frame k)
                  (begin
                    (ev (cadar bs) frame
                        (kont (v)
                          (name-procedure! v (caar bs))
                          (set-cdr! (assq (caar bs) (car frame)) v)
                          (loop (cdr bs)))))))))))

    (define (sf-cond x env k)
      (if (not (form-length x)) (bad-syntax x "cond"))
      (let loop ((clauses (cdr x)))
        (if (null? clauses)
            (k unspecified)
            (let* ((c (car clauses))
                   (n (form-length c)))
              (if (not (and n (> n 0))) (bad-syntax x "cond clause"))
              (if (eq? (car c) 'else)
                  (ev-seq (cdr c) env k)
                  (begin
                    (ev (car c) env
                        (kont (v)
                          (cond ((not v) (loop (cdr clauses)))
                                ((= n 1) (k v))
                                ((eq? (cadr c) '=>)
                                 (if (not (= n 3)) (bad-syntax x "cond =>"))
                                 (ev (caddr c) env
                                     (kont (f) (app f (list v) k))))
                                (else (ev-seq (cdr c) env k)))))))))))

    (define (sf-case x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 2))) (bad-syntax x "case"))
        (ev (cadr x) env
            (kont (key)
              (let loop ((clauses (cddr x)))
                (if (null? clauses)
                    (k unspecified)
                    (let ((c (car clauses)))
                      (if (not (and (pair? c) (form-length c) (pair? (cdr c))))
                          (bad-syntax x "case clause"))
                      (cond ((eq? (car c) 'else) (ev-seq (cdr c) env k))
                            ((not (form-length (car c))) (bad-syntax x "case clause"))
                            ((memv key (car c)) (ev-seq (cdr c) env k))
                            (else (loop (cdr clauses)))))))))))

    (define (sf-and x env k)
      (if (not (form-length x)) (bad-syntax x "and"))
      (let loop ((xs (cdr x)))
        (cond ((null? xs) (k #t))
              ((null? (cdr xs)) (ev (car xs) env k))
              (else
               (ev (car xs) env (kont (v) (if v (loop (cdr xs)) (k #f))))))))

    (define (sf-or x env k)
      (if (not (form-length x)) (bad-syntax x "or"))
      (let loop ((xs (cdr x)))
        (cond ((null? xs) (k #f))
              ((null? (cdr xs)) (ev (car xs) env k))
              (else
               (ev (car xs) env (kont (v) (if v (k v) (loop (cdr xs)))))))))

    (define (sf-when x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "when"))
        (ev (cadr x) env
            (kont (c) (if c (ev-seq (cddr x) env k) (k unspecified))))))

    (define (sf-unless x env k)
      (let ((n (form-length x)))
        (if (not (and n (>= n 3))) (bad-syntax x "unless"))
        (ev (cadr x) env
            (kont (c) (if c (k unspecified) (ev-seq (cddr x) env k))))))

    (define (sf-quasiquote x env k)
      (if (not (eqv? (form-length x) 2)) (bad-syntax x "quasiquote"))
      (qq (cadr x) 1 env k))

    (define (one-arg? x)
      (and (pair? (cdr x)) (null? (cddr x))))

    (define (qq t depth env k)
      (tick!)
      (cond
       ((pair? t)
        (let ((h (car t)))
          (cond
           ((and (eq? h 'unquote) (one-arg? t))
            (if (= depth 1)
                (ev (cadr t) env k)
                (begin
                  (qq (cadr t) (- depth 1) env
                      (kont (v) (alloc! 2) (k (list 'unquote v)))))))
           ((and (eq? h 'quasiquote) (one-arg? t))
            (qq (cadr t) (+ depth 1) env
                (kont (v) (alloc! 2) (k (list 'quasiquote v)))))
           ((and (pair? h) (eq? (car h) 'unquote-splicing) (one-arg? h))
            (if (= depth 1)
                (ev (cadr h) env
                    (kont (spliced)
                      (let ((n (form-length spliced)))
                        (if (not n) (kerror "unquote-splicing of a non-list" spliced))
                        (qq (cdr t) depth env
                            (kont (rest)
                              (alloc! n)
                              (k (append-copy spliced rest)))))))
                (qq (cadr h) (- depth 1) env
                    (kont (v)
                      (qq (cdr t) depth env
                          (kont (rest)
                            (alloc! 3)
                            (k (cons (list 'unquote-splicing v) rest))))))))
           (else
            (qq h depth env
                (kont (a)
                  (qq (cdr t) depth env
                      (kont (d) (alloc! 1) (k (cons a d))))))))))
       ((vector? t)
        (qq (vector->list t) depth env
            (kont (l) (alloc! (+ 1 (length l))) (k (list->vector l)))))
       (else (k t))))

    (define (append-copy xs tail)
      (reverse-onto (reverse xs) tail))

    (define special-forms
      (list (cons 'quote sf-quote)
            (cons 'quasiquote sf-quasiquote)
            (cons 'lambda sf-lambda)
            (cons 'if sf-if)
            (cons 'define sf-define)
            (cons 'define-macro sf-define-macro)
            (cons 'set! sf-set!)
            (cons 'begin sf-begin)
            (cons 'let sf-let)
            (cons 'let* sf-let*)
            (cons 'letrec sf-letrec)
            (cons 'letrec* sf-letrec)
            (cons 'cond sf-cond)
            (cons 'case sf-case)
            (cons 'and sf-and)
            (cons 'or sf-or)
            (cons 'when sf-when)
            (cons 'unless sf-unless)))

    ;; symbol -> (forced? . handler); `if` is (#f . sf-if), `%if` is
    ;; (#t . sf-if).
    (define kernel-forms
      (let ((t (make-hash-table eq?)))
        (for-each
         (lambda (p)
           (hash-table-set! t (car p) (cons #f (cdr p)))
           (hash-table-set! t
                            (string->symbol
                             (string-append "%" (symbol->string (car p))))
                            (cons #t (cdr p))))
         special-forms)
        t))

    (define (special-form-names) (map car special-forms))

    ;; ------------------------------------------------------------------
    ;; Primitive helpers
    ;;
    ;; A non-cps primitive receives its argument list and returns a value.

    (define (p0 f) (lambda (a) (f)))
    (define (p1 f) (lambda (a) (f (car a))))
    (define (p2 f) (lambda (a) (f (car a) (cadr a))))
    (define (p3 f) (lambda (a) (f (car a) (cadr a) (caddr a))))
    (define (p12 f) (lambda (a) (if (null? (cdr a)) (f (car a)) (f (car a) (cadr a)))))

    (define (list-length-or-error x who)
      (let ((n (form-length x)))
        (if n n (kerror (string-append who ": not a proper list") x))))

    ;; Numbers are exact and at most 4096 bits.
    (define number-limit (expt 2 4096))
    (define negative-number-limit (- number-limit))

    ;; Fast path first: comparing a small integer against a bignum is
    ;; slow on Chibi.
    (define (chk n)
      (cond ((and (exact-integer? n) (< -1000000000 n 1000000000)) n)
            ((exact-integer? n)
             (if (< negative-number-limit n number-limit)
                 n
                 (kerror "number too large")))
            ((and (number? n) (exact? n))
             (chk (numerator n))
             (chk (denominator n))
             n)
            (else (kerror "not an exact number" n))))

    (define (num x)
      (if (and (number? x) (exact? x)) x (kerror "not a number" x)))

;; Chibi calls its variadic + - * / very slowly when they are passed
    ;; as values, so the folds below use these two-argument wrappers.
    (define (add2 a b) (+ a b))
    (define (sub2 a b) (- a b))
    (define (mul2 a b) (* a b))
    (define (div2 a b) (/ a b))
    (define (gcd2 a b) (gcd a b))
    (define (lcm2 a b) (lcm a b))

    (define (fold-numbers op init args)
      (let loop ((acc init) (xs args))
        (if (null? xs) acc (loop (chk (op acc (num (car xs)))) (cdr xs)))))

    (define (arith-minus a)
      (if (null? (cdr a))
          (chk (- (num (car a))))
          (fold-numbers sub2 (num (car a)) (cdr a))))

    (define (arith-divide a)
      (if (null? (cdr a))
          (chk (/ 1 (num (car a))))
          (fold-numbers div2 (num (car a)) (cdr a))))

    (define (compare-chain test)
      (lambda (a)
        (let loop ((x (num (car a))) (xs (cdr a)))
          (cond ((null? xs) #t)
                ((test x (num (car xs))) (loop (car xs) (cdr xs)))
                (else
                 ;; still check the remaining arguments are numbers
                 (for-each num xs)
                 #f)))))

    (define (extremum better?)
      (lambda (a)
        (let loop ((m (num (car a))) (xs (cdr a)))
          (cond ((null? xs) m)
                ((better? (num (car xs)) m) (loop (car xs) (cdr xs)))
                (else (loop m (cdr xs)))))))

    (define (game-expt base e)
      (num base)
      (if (not (exact-integer? e)) (kerror "expt: exponent must be an exact integer" e))
      (if (and (> (abs e) 4096) (not (memv base '(0 1 -1))))
          (kerror "number too large"))
      (chk (expt base e)))

    (define (game-equal? a b)
      (let loop ((stack (list (cons a b))))
        (if (null? stack)
            #t
            (let ((x (caar stack)) (y (cdar stack)) (rest (cdr stack)))
              (tick!)
              (cond ((eqv? x y) (loop rest))
                    ((and (pair? x) (pair? y))
                     (loop (cons (cons (car x) (car y))
                                 (cons (cons (cdr x) (cdr y)) rest))))
                    ((and (string? x) (string? y))
                     (and (string=? x y) (loop rest)))
                    ((and (vector? x) (vector? y))
                     (and (= (vector-length x) (vector-length y))
                          (loop (cons (cons (vector->list x) (vector->list y))
                                      rest))))
                    (else #f))))))

    (define (game-list . xs) xs)

    (define (game-length l)
      (let ((n (list-length-or-error l "length")))
        (spend! n)
        n))

    (define (game-append a)
      ;; (append l1 l2 ... last): copies all but the last
      (if (null? a)
          '()
          (let loop ((ls (reverse a)) (result #f))
            (cond ((null? ls) result)
                  ((not result) (loop (cdr ls) (car ls)))
                  (else
                   (let ((n (list-length-or-error (car ls) "append")))
                     (spend! n)
                     (alloc! n)
                     (loop (cdr ls) (append-copy (car ls) result))))))))

    (define (game-reverse l)
      (let ((n (list-length-or-error l "reverse")))
        (spend! n)
        (alloc! n)
        (reverse l)))

    (define (game-list-tail l k)
      (if (not (and (exact-integer? k) (>= k 0))) (kerror "list-tail: bad index" k))
      (spend! k)
      (let loop ((l l) (k k))
        (cond ((= k 0) l)
              ((pair? l) (loop (cdr l) (- k 1)))
              (else (kerror "list-tail: list too short")))))

    (define (game-list-ref l k)
      (let ((t (game-list-tail l k)))
        (if (pair? t) (car t) (kerror "list-ref: index out of range" k))))

    (define (mem-by same?)
      (lambda (x l)
        (let loop ((l l))
          (tick!)
          (cond ((null? l) #f)
                ((not (pair? l)) (kerror "not a proper list"))
                ((same? x (car l)) l)
                (else (loop (cdr l)))))))

    (define (ass-by same?)
      (lambda (x l)
        (let loop ((l l))
          (tick!)
          (cond ((null? l) #f)
                ((not (pair? l)) (kerror "not a proper list"))
                ((not (pair? (car l))) (kerror "not an association list"))
                ((same? x (caar l)) (car l))
                (else (loop (cdr l)))))))

    (define (game-list? x)
      (let loop ((x x) (n 0))
        (cond ((null? x) (spend! n) #t)
              ((pair? x) (loop (cdr x) (+ n 1)))
              (else (spend! n) #f))))

    (define (string-units n) (+ 1 (quotient n 8)))

    (define (game-string-append a)
      (let loop ((xs a) (total 0))
        (if (pair? xs)
            (begin
              (if (not (string? (car xs))) (kerror "string-append: not a string" (car xs)))
              (loop (cdr xs) (+ total (string-length (car xs)))))
            (begin
              (alloc! (string-units total))
              (spend! total)
              (let ((out (open-output-string)))
                (for-each (lambda (s) (write-string s out)) a)
                (get-output-string out))))))

    (define (game-substring s start . end)
      (let ((e (if (null? end) (string-length s) (car end))))
        (spend! (max 0 (- e start)))
        (alloc! (string-units (max 0 (- e start))))
        (substring s start e)))

    (define (string-compare test)
      (lambda (a)
        (let loop ((x (car a)) (xs (cdr a)))
          (cond ((null? xs) #t)
                (else
                 (spend! (string-length x))
                 (if (test x (car xs)) (loop (car xs) (cdr xs)) #f))))))

    (define (game-string->list s)
      (spend! (string-length s))
      (alloc! (string-length s))
      (string->list s))

    (define (game-list->string l)
      (let ((n (list-length-or-error l "list->string")))
        (spend! n)
        (alloc! (string-units n))
        (list->string l)))

    (define (game-string . chars) (game-list->string chars))

    (define (game-make-string n . fill)
      (if (not (and (exact-integer? n) (>= n 0))) (kerror "make-string: bad length" n))
      (alloc! (string-units n))
      (spend! n)
      (make-string n (if (null? fill) #\space (car fill))))

    (define (game-string->symbol s)
      (spend! (string-length s))
      (alloc! (string-units (string-length s)))
      (string->symbol s))

    (define (game-symbol->string s)
      (let ((str (symbol->string s)))
        (spend! (string-length str))
        (alloc! (string-units (string-length str)))
        (string-copy str)))

    (define (game-string->number s . radix)
      (spend! (string-length s))
      (if (> (string-length s) 1200)
          #f
          (let ((r (guard (e (#t #f))
                     (if (null? radix) (string->number s) (string->number s (car radix))))))
            (and r (exact? r) r))))

    (define (game-number->string n . radix)
      (num n)
      (let ((s (if (null? radix) (number->string n) (number->string n (car radix)))))
        (alloc! (string-units (string-length s)))
        s))

    (define (game-string-map-case f)
      (lambda (s)
        (spend! (string-length s))
        (alloc! (string-units (string-length s)))
        (f s)))

    (define (game-make-vector n . fill)
      (if (not (and (exact-integer? n) (>= n 0))) (kerror "make-vector: bad length" n))
      (alloc! (+ 1 n))
      (spend! n)
      (make-vector n (if (null? fill) 0 (car fill))))

    (define (game-vector . xs) (game-list->vector xs))

    (define (game-list->vector l)
      (let ((n (list-length-or-error l "list->vector")))
        (spend! n)
        (alloc! (+ 1 n))
        (list->vector l)))

    (define (game-vector->list v)
      (spend! (vector-length v))
      (alloc! (vector-length v))
      (vector->list v))

    (define gensym-counter 0)

    (define (game-gensym . prefix)
      (set! gensym-counter (+ gensym-counter 1))
      (alloc! 2)
      (string->symbol
       (string-append (if (null? prefix) "g" (symbol->string (car prefix)))
                      "%" (number->string gensym-counter))))

    (define (game-string->datum s)
      (spend! (string-length s))
      (let ((d (guard (e ((and (signal? e) (memq (signal-kind e) '(read-error incomplete)))
                          (kerror (string-append "string->datum: " (signal-message e))
                                  s)))
                 (read-one-from-string s))))
        (alloc! (string-units (string-length s)))
        d))

    (define (game-datum->string d)
      (let ((s (write-value d)))
        (spend! (string-length s))
        (alloc! (string-units (string-length s)))
        s))

    (define (game-display->string d)
      (let ((s (display-value d)))
        (spend! (string-length s))
        (alloc! (string-units (string-length s)))
        s))

    (define (game-error-prim args k)
      (let ((msg (car args)))
        (raise (make-signal 'error
                            (if (string? msg) msg (write-value msg))
                            (cdr args)))))

    (define (game-apply args k)
      ;; (apply f a ... lst)
      (let* ((f (car args))
             (rev (reverse (cdr args)))
             (last (car rev))
             (n (list-length-or-error last "apply")))
        (alloc! (+ n (length rev)))
        (app f (reverse-onto (cdr rev) last) k)))

    (define (game-call/cc args k)
      (alloc! 1)
      (app (car args) (list (make-kont k)) k))

    (define (bool-of f) (lambda (a) (if (f (car a)) #t #f)))

    (define (char-compare test)
      (lambda (a)
        (let loop ((x (car a)) (xs (cdr a)))
          (cond ((null? xs) #t)
                ((test x (car xs)) (loop (car xs) (cdr xs)))
                (else #f)))))

    (define (prim name lo hi proc) (make-primitive name lo hi #f proc))
    (define (cps-prim name lo hi proc) (make-primitive name lo hi #t proc))

    (define (cxr name path)
      ;; path is applied right to left, as in the name: cadr = car of cdr
      (prim name 1 1
            (lambda (a)
              (let loop ((x (car a)) (ops (reverse path)))
                (cond ((null? ops) x)
                      ((not (pair? x)) (kerror (string-append (symbol->string name) ": not a pair") (car a)))
                      ((eq? (car ops) 'a) (loop (car x) (cdr ops)))
                      (else (loop (cdr x) (cdr ops))))))))

    (define (make-primitives)
      (list
       ;; pairs and lists
       (prim 'cons 2 2 (lambda (a) (alloc! 1) (cons (car a) (cadr a))))
       (cxr 'car '(a)) (cxr 'cdr '(d))
       (cxr 'caar '(a a)) (cxr 'cadr '(a d)) (cxr 'cdar '(d a)) (cxr 'cddr '(d d))
       (cxr 'caddr '(a d d)) (cxr 'cdddr '(d d d)) (cxr 'cadddr '(a d d d))
       (prim 'list 0 #f (lambda (a) (alloc! (length a)) (list-copy a)))
       (prim 'length 1 1 (p1 game-length))
       (prim 'append 0 #f game-append)
       (prim 'reverse 1 1 (p1 game-reverse))
       (prim 'list-tail 2 2 (p2 game-list-tail))
       (prim 'list-ref 2 2 (p2 game-list-ref))
       (prim 'memq 2 2 (p2 (mem-by eq?)))
       (prim 'memv 2 2 (p2 (mem-by eqv?)))
       (prim 'assq 2 2 (p2 (ass-by eq?)))
       (prim 'assv 2 2 (p2 (ass-by eqv?)))
       (prim 'list? 1 1 (p1 game-list?))

       ;; type predicates and equivalence
       (prim 'pair? 1 1 (bool-of pair?))
       (prim 'null? 1 1 (bool-of null?))
       (prim 'symbol? 1 1 (bool-of symbol?))
       (prim 'string? 1 1 (bool-of string?))
       (prim 'char? 1 1 (bool-of char?))
       (prim 'boolean? 1 1 (bool-of boolean?))
       (prim 'number? 1 1 (bool-of number?))
       (prim 'integer? 1 1 (bool-of exact-integer?))
       (prim 'exact-integer? 1 1 (bool-of exact-integer?))
       (prim 'rational? 1 1 (bool-of number?))
       (prim 'exact? 1 1 (lambda (a) (exact? (num (car a)))))
       (prim 'vector? 1 1 (bool-of vector?))
       (prim 'procedure? 1 1 (bool-of game-procedure?))
       (prim 'eq? 2 2 (p2 eq?))
       (prim 'eqv? 2 2 (p2 eqv?))
       (prim 'equal? 2 2 (p2 game-equal?))

       ;; numbers
       (prim '+ 0 #f (lambda (a) (fold-numbers add2 0 a)))
       (prim '* 0 #f (lambda (a) (fold-numbers mul2 1 a)))
       (prim '- 1 #f arith-minus)
       (prim '/ 1 #f arith-divide)
       (prim '= 1 #f (compare-chain =))
       (prim '< 1 #f (compare-chain <))
       (prim '> 1 #f (compare-chain >))
       (prim '<= 1 #f (compare-chain <=))
       (prim '>= 1 #f (compare-chain >=))
       (prim 'max 1 #f (extremum >))
       (prim 'min 1 #f (extremum <))
       (prim 'abs 1 1 (lambda (a) (chk (abs (num (car a))))))
       (prim 'quotient 2 2 (p2 quotient))
       (prim 'remainder 2 2 (p2 remainder))
       (prim 'modulo 2 2 (p2 modulo))
       (prim 'floor-quotient 2 2 (p2 floor-quotient))
       (prim 'floor-remainder 2 2 (p2 floor-remainder))
       (prim 'truncate-quotient 2 2 (p2 truncate-quotient))
       (prim 'truncate-remainder 2 2 (p2 truncate-remainder))
       (prim 'gcd 0 #f (lambda (a) (fold-numbers gcd2 0 a)))
       (prim 'lcm 0 #f (lambda (a) (fold-numbers lcm2 1 a)))
       (prim 'numerator 1 1 (lambda (a) (numerator (num (car a)))))
       (prim 'denominator 1 1 (lambda (a) (denominator (num (car a)))))
       (prim 'floor 1 1 (lambda (a) (floor (num (car a)))))
       (prim 'ceiling 1 1 (lambda (a) (ceiling (num (car a)))))
       (prim 'round 1 1 (lambda (a) (round (num (car a)))))
       (prim 'truncate 1 1 (lambda (a) (truncate (num (car a)))))
       (prim 'expt 2 2 (p2 game-expt))
       (prim 'square 1 1 (lambda (a) (chk (* (num (car a)) (car a)))))
       (prim 'zero? 1 1 (lambda (a) (zero? (num (car a)))))
       (prim 'positive? 1 1 (lambda (a) (positive? (num (car a)))))
       (prim 'negative? 1 1 (lambda (a) (negative? (num (car a)))))
       (prim 'odd? 1 1 (p1 odd?))
       (prim 'even? 1 1 (p1 even?))
       (prim 'number->string 1 2 (lambda (a) (if (null? (cdr a)) (game-number->string (car a)) (game-number->string (car a) (cadr a)))))
       (prim 'string->number 1 2 (lambda (a) (if (null? (cdr a)) (game-string->number (car a)) (game-string->number (car a) (cadr a)))))

       ;; symbols
       (prim 'symbol->string 1 1 (p1 game-symbol->string))
       (prim 'string->symbol 1 1 (p1 game-string->symbol))
       (prim 'gensym 0 1 (lambda (a) (if (null? a) (game-gensym) (game-gensym (car a)))))

       ;; characters
       (prim 'char->integer 1 1 (p1 char->integer))
       (prim 'integer->char 1 1 (p1 integer->char))
       (prim 'char=? 1 #f (char-compare char=?))
       (prim 'char<? 1 #f (char-compare char<?))
       (prim 'char>? 1 #f (char-compare char>?))
       (prim 'char<=? 1 #f (char-compare char<=?))
       (prim 'char>=? 1 #f (char-compare char>=?))
       (prim 'char-alphabetic? 1 1 (p1 char-alphabetic?))
       (prim 'char-numeric? 1 1 (p1 char-numeric?))
       (prim 'char-whitespace? 1 1 (p1 char-whitespace?))
       (prim 'char-upper-case? 1 1 (p1 char-upper-case?))
       (prim 'char-lower-case? 1 1 (p1 char-lower-case?))
       (prim 'char-upcase 1 1 (p1 char-upcase))
       (prim 'char-downcase 1 1 (p1 char-downcase))
       (prim 'digit-value 1 1 (p1 digit-value))

       ;; strings
       (prim 'string-length 1 1 (p1 string-length))
       (prim 'string-ref 2 2 (p2 string-ref))
       (prim 'substring 2 3 (lambda (a) (if (null? (cddr a)) (game-substring (car a) (cadr a)) (game-substring (car a) (cadr a) (caddr a)))))
       (prim 'string-append 0 #f game-string-append)
       (prim 'string 0 #f (lambda (a) (game-list->string a)))
       (prim 'make-string 1 2 (lambda (a) (if (null? (cdr a)) (game-make-string (car a)) (game-make-string (car a) (cadr a)))))
       (prim 'string-copy 1 1 (lambda (a) (game-substring (car a) 0)))
       (prim 'string=? 1 #f (string-compare string=?))
       (prim 'string<? 1 #f (string-compare string<?))
       (prim 'string>? 1 #f (string-compare string>?))
       (prim 'string<=? 1 #f (string-compare string<=?))
       (prim 'string>=? 1 #f (string-compare string>=?))
       (prim 'string->list 1 1 (p1 game-string->list))
       (prim 'list->string 1 1 (p1 game-list->string))
       (prim 'string-upcase 1 1 (p1 (game-string-map-case string-upcase)))
       (prim 'string-downcase 1 1 (p1 (game-string-map-case string-downcase)))

       ;; vectors (immutable)
       (prim 'vector 0 #f (lambda (a) (game-list->vector a)))
       (prim 'make-vector 1 2 (lambda (a) (if (null? (cdr a)) (game-make-vector (car a)) (game-make-vector (car a) (cadr a)))))
       (prim 'vector-length 1 1 (p1 vector-length))
       (prim 'vector-ref 2 2 (p2 vector-ref))
       (prim 'vector->list 1 1 (p1 game-vector->list))
       (prim 'list->vector 1 1 (p1 game-list->vector))

       ;; code as data
       (prim 'string->datum 1 1 (p1 game-string->datum))
       (prim 'datum->string 1 1 (p1 game-datum->string))
       (prim 'display->string 1 1 (p1 game-display->string))

       ;; control
       (cps-prim 'apply 2 #f game-apply)
       (cps-prim 'call/cc 1 1 game-call/cc)
       (cps-prim 'call-with-current-continuation 1 1 game-call/cc)
       (cps-prim 'error 1 #f game-error-prim)))

    (define (primitive-names) (map primitive-name (make-primitives)))

    ;; ------------------------------------------------------------------
    ;; Interface

    ;; A fresh environment holding only the primitives.
    (define (make-kernel-env)
      (set! gensym-counter 0)
      (let ((t (make-hash-table eq?)))
        (for-each (lambda (p) (env-define! t (primitive-name p) p))
                  (make-primitives))
        t))

    (define (host-error->result e)
      (cond ((signal? e)
             (case (signal-kind e)
               ((out-of-fuel) (list 'out-of-fuel))
               ((out-of-memory) (list 'out-of-memory))
               (else (list 'error (signal-message e) (signal-irritants e)))))
            ((error-object? e)
             (list 'error (error-object-message e) (error-object-irritants e)))
            (else (list 'error "host exception" (list e)))))

    ;; => (ok value fuel-left memory-left)
    ;;  | (error message irritants) | (out-of-fuel) | (out-of-memory)
    (define (kernel-eval expr env fuel-budget memory-budget)
      (set! fuel fuel-budget)
      (set! memory memory-budget)
      (set! kont-depth 0)
      (guard (e (#t (host-error->result e)))
        (let ((v (ev expr env (lambda (v) v))))
          (list 'ok v fuel memory))))

    ;; Reads every datum in the string and evaluates them in order,
    ;; sharing one budget. Returns like kernel-eval, with the value of
    ;; the last form.
    (define (kernel-load-source source env fuel-budget memory-budget)
      (let ((read (guard (e ((signal? e) (cons #f e)))
                    (cons #t (read-all-from-string source)))))
        (if (not (car read))
            (list 'error
                  (string-append "read error: " (signal-message (cdr read)))
                  (signal-irritants (cdr read)))
            (let loop ((forms (cdr read))
                       (result (list 'ok unspecified fuel-budget memory-budget)))
              (if (or (null? forms) (not (eq? (car result) 'ok)))
                  result
                  (loop (cdr forms)
                        (kernel-eval (car forms) env (caddr result) (cadddr result))))))))))
