;; Test suite for the Phase 1 kernel evaluator.
;; Run: chibi-scheme -I src tests/kernel-test.scm

(import (scheme base) (scheme write) (scheme file) (scheme process-context)
        (metanomicon kernel) (metanomicon printer) (metanomicon prelude))

(define passed 0)
(define failed 0)

(define (report-failure name expected got)
  (set! failed (+ failed 1))
  (display "FAIL ") (display name) (newline)
  (display "  expected: ") (display expected) (newline)
  (display "  got:      ") (display got) (newline))

(define (fresh-env) (make-standard-env))

;; Evaluate source in a fresh standard env; compare the printed value.
(define (check name source expected)
  (let ((r (kernel-load-source source (fresh-env) 2000000 2000000)))
    (if (eq? (car r) 'ok)
        (let ((got (write-value (cadr r))))
          (if (string=? got expected)
              (set! passed (+ passed 1))
              (report-failure name expected got)))
        (report-failure name expected r))))

;; Expect a failure of the given kind (error, out-of-fuel, out-of-memory),
;; and for errors, a message containing the given text.
(define (check-fails name source kind . message)
  (let ((r (kernel-load-source source (fresh-env) 500000 20000)))
    (if (and (eq? (car r) kind)
             (or (null? message)
                 (string-contains (cadr r) (car message))))
        (set! passed (+ passed 1))
        (report-failure name (cons kind message) r))))

(define (string-contains s sub)
  (let ((n (string-length s)) (m (string-length sub)))
    (let loop ((i 0))
      (cond ((> (+ i m) n) #f)
            ((string=? (substring s i (+ i m)) sub) #t)
            (else (loop (+ i 1)))))))

;;; ------------------------------------------------------------------
;;; Basics

(check "self-evaluating" "(list 1 -2 3/4 \"s\" #\\a #t #f)" "(1 -2 3/4 \"s\" #\\a #t #f)")
(check "quote" "'(a b . c)" "(a b . c)")
(check "vectors" "#(1 (2) \"x\")" "#(1 (2) \"x\")")
(check "arithmetic" "(list (+ 1 2 3) (- 10 4 3) (* 2 3 4) (/ 1 3) (- 5))" "(6 3 24 1/3 -5)")
(check "comparisons" "(list (< 1 2 3) (< 1 3 2) (= 2 2) (>= 3 3 1))" "(#t #f #t #t)")
(check "integer ops" "(list (quotient 17 5) (remainder -17 5) (modulo -17 5) (gcd 12 18) (expt 2 10))" "(3 -2 3 6 1024)")
(check "bignums" "(expt 3 100)" "515377520732011331036461129765621272702107522001")
(check "if" "(list (if #t 1 2) (if #f 1 2) (if '() 'empty-is-true 'no))" "(1 2 empty-is-true)")
(check "define and call" "(define (sq x) (* x x)) (sq 12)" "144")
(check "closures" "(define (adder n) (lambda (x) (+ x n))) ((adder 5) 10)" "15")
(check "rest args" "((lambda (a . rest) (list a rest)) 1 2 3)" "(1 (2 3))")
(check "variadic lambda" "((lambda args args) 1 2)" "(1 2)")
(check "set!" "(define x 1) (set! x (+ x 1)) x" "2")
(check "let" "(let ((x 1) (y 2)) (+ x y))" "3")
(check "let*" "(let* ((x 1) (y (+ x 1))) (list x y))" "(1 2)")
(check "letrec" "(letrec ((ev? (lambda (n) (if (= n 0) #t (od? (- n 1))))) (od? (lambda (n) (if (= n 0) #f (ev? (- n 1)))))) (ev? 100))" "#t")
(check "named let" "(let loop ((i 0) (acc '())) (if (= i 3) acc (loop (+ i 1) (cons i acc))))" "(2 1 0)")
(check "internal define" "(define (f) (define a 1) (define (g) (+ a 1)) (g)) (f)" "2")
(check "cond" "(list (cond ((assv 2 '((1 . a) (2 . b))) => cdr) (else 'no)) (cond (#f 1) (else 2)) (cond (5)))" "(b 2 5)")
(check "case" "(list (case 3 ((1 2) 'low) ((3 4) 'mid) (else 'high)) (case 'z ((a) 1) (else 'other)))" "(mid other)")
(check "and/or" "(list (and) (and 1 2) (and 1 #f 3) (or) (or #f 2) (or #f #f))" "(#t 2 #f #f 2 #f)")
(check "when/unless" "(list (when #t 1 2) (unless #f 3))" "(2 3)")
(check "begin" "(begin 1 2 3)" "3")
(check "strings" "(list (string-append \"ab\" \"cd\") (string-length \"hello\") (substring \"hello\" 1 3) (string->symbol \"x\") (symbol->string 'y))" "(\"abcd\" 5 \"el\" x \"y\")")
(check "string case" "(list (string-upcase \"abC\") (string-downcase \"ABc\"))" "(\"ABC\" \"abc\")")
(check "string->number" "(list (string->number \"42\") (string->number \"1.5\") (string->number \"x\"))" "(42 #f #f)")
(check "chars" "(list (char->integer #\\A) (char-upcase #\\a) (string->list \"ab\"))" "(65 #\\A (#\\a #\\b))")
(check "equal?" "(list (equal? '(1 (2 #(3))) '(1 (2 #(3)))) (equal? \"a\" \"a\") (eq? 'a 'a) (equal? '(1) '(2)))" "(#t #t #t #f)")
(check "apply" "(apply + 1 2 '(3 4))" "10")
(check "comments" "; line\n#| block #| nested |# |# #;(ignored) 42" "42")

;;; ------------------------------------------------------------------
;;; Prelude

(check "map" "(map + '(1 2 3) '(10 20 30))" "(11 22 33)")
(check "for-each" "(define acc '()) (for-each (lambda (x) (set! acc (cons x acc))) '(1 2 3)) acc" "(3 2 1)")
(check "filter/fold" "(list (filter odd? '(1 2 3 4 5)) (fold-left + 0 '(1 2 3)) (fold-right cons '() '(1 2)))" "((1 3 5) 6 (1 2))")
(check "assoc/member" "(list (assoc \"b\" '((\"a\" . 1) (\"b\" . 2))) (member '(2) '((1) (2) (3))))" "((\"b\" . 2) ((2) (3)))")
(check "sort" "(sort '(5 3 9 1 3) <)" "(1 3 3 5 9)")
(check "alist-set" "(alist-set '((a . 1) (b . 2)) 'a 9)" "((a . 9) (b . 2))")
(check "alist-set new" "(alist-set '((a . 1)) 'c 3)" "((a . 1) (c . 3))")
(check "iota" "(iota 5 1)" "(1 2 3 4 5)")
(check "string-join" "(string-join '(\"a\" \"b\" \"c\") \", \")" "\"a, b, c\"")

;;; ------------------------------------------------------------------
;;; Quasiquote and macros

(check "quasiquote" "(let ((x 1) (l '(2 3))) `(a ,x ,@l b))" "(a 1 2 3 b)")
(check "quasiquote vector" "(let ((x 1)) `#(a ,x))" "#(a 1)")
(check "nested quasiquote" "(let ((x 1)) `(a `(b ,(c ,x))))" "(a `(b ,(c 1)))")
(check "define-macro" "(define-macro (my-unless test . body) `(if ,test #f (begin ,@body))) (my-unless #f 1 2)" "2")
(check "macro with gensym"
       "(define-macro (swap! a b) (let ((t (gensym))) `(let ((,t ,a)) (set! ,a ,b) (set! ,b ,t))))
        (define x 1) (define t 2) (swap! x t) (list x t)"
       "(2 1)")
(check "deliberate capture"
       "(define-macro (aif test then else) `(let ((it ,test)) (if it ,then ,else)))
        (aif (assq 'b '((a . 1) (b . 2))) (cdr it) 'none)"
       "2")
(check "macro redefinition changes later uses"
       "(define-macro (twice x) `(list ,x ,x))
        (define (f) (twice 1))
        (define a (f))
        (define-macro (twice x) `(list ,x ,x ,x))
        (list a (f))"
       "((1 1) (1 1 1))")
(check "shadowing a special form with a macro"
       "(define-macro (if c a b) `(%cond (,c ,b) (else ,a)))
        (if #t 'yes 'no)"
       "no")
(check "%forms survive shadowing"
       "(define (cond . x) 'shadowed) (list (cond 1) (%cond (#t 'kernel)))"
       "(shadowed kernel)")

;;; ------------------------------------------------------------------
;;; Laws may redefine anything above the kernel

(check "the not coup"
       "(define (not x) x) (list (not #t) (filter (lambda (x) (not x)) '(1 #f 2)))"
       "(#t (1 2))")
(check "redefining a primitive"
       "(define (+ . xs) 'nope) (+ 1 2)"
       "nope")
(check "redefinition reaches old callers"
       "(define (helper) 1) (define (user) (helper)) (define (helper) 2) (user)"
       "2")

;;; ------------------------------------------------------------------
;;; Control

(check "call/cc escape" "(+ 1 (call/cc (lambda (k) (+ 10 (k 5)))))" "6")
(check "call/cc early exit from loop"
       "(call/cc (lambda (return) (for-each (lambda (x) (if (> x 2) (return x))) '(1 2 3 4)) 'none))"
       "3")
(check "re-entrant continuation"
       "(let ((saved #f) (count 0))
          (let ((r (+ 100 (call/cc (lambda (k) (set! saved k) 1)))))
            (set! count (+ count 1))
            (if (< count 3) (saved count))
            (list r count)))"
       "(102 3)")
(check "tail calls run in constant space"
       "(let loop ((i 0)) (if (< i 100000) (loop (+ i 1)) i))"
       "100000")
(check "deep non-tail recursion"
       "(define (count n) (if (= n 0) 0 (+ 1 (count (- n 1))))) (count 50000)"
       "50000")
(check "long lists through primitives"
       "(length (append (iota 30000) (reverse (iota 30000))))"
       "60000")

;;; ------------------------------------------------------------------
;;; Code as data

(check "datum->string" "(datum->string '(a \"b\" #\\c 'd #(1 2) . e))" "\"(a \\\"b\\\" #\\\\c 'd #(1 2) . e)\"")
(check "string->datum" "(string->datum \"(define (f x) (* x 2))\")" "(define (f x) (* x 2))")
(check "round trip odd symbols" "(string->datum (datum->string (list (string->symbol \"a b\") (string->symbol \"12\"))))" "(|a b| |12|)")
(check "a law that reads its own source"
       "(define source \"(lambda (n) (string-length source))\")
        (define me ((lambda () (define f (string->datum source)) f)))
        (length me)"
       "3")

;;; ------------------------------------------------------------------
;;; Errors and limits

(check-fails "unbound variable" "(nope 1)" 'error "unbound variable")
(check-fails "car of non-pair" "(car 5)" 'error "car")
(check-fails "user error" "(error \"custom failure\" 1)" 'error "custom failure")
(check-fails "wrong arity" "((lambda (x) x))" 'error "wrong number of arguments")
(check-fails "not a procedure" "(5 6)" 'error "not a procedure")
(check-fails "bad syntax" "(if)" 'error "bad syntax")
(check-fails "unassigned letrec" "(letrec ((a b) (b 1)) a)" 'error "before it was assigned")
(check-fails "set! unbound" "(set! nothing 1)" 'error "unbound")
(check-fails "read error" "(1 2" 'error "unexpected end")
(check-fails "inexact numbers" "1.5" 'error "inexact")
(check-fails "number too large" "(expt 2 5000)" 'error "too large")
(check-fails "multiplying up" "(let loop ((n 2)) (loop (* n n)))" 'error "too large")
(check-fails "division by zero" "(/ 1 0)" 'error)
(check-fails "macro as value" "(define-macro (m) 1) (list m)" 'error "macro")
(check-fails "runaway loop" "(let loop () (loop))" 'out-of-fuel)
(check-fails "runaway recursion" "(define (f) (+ 1 (f))) (f)" 'out-of-memory)
(check-fails "runaway allocation" "(let loop ((l '())) (loop (cons 1 l)))" 'out-of-memory)
(check-fails "huge vector" "(make-vector 100000000)" 'out-of-memory)
(check-fails "huge string" "(make-string 100000000)" 'out-of-memory)
(check-fails "string doubling" "(let loop ((s \"ab\")) (loop (string-append s s)))" 'out-of-memory)

;;; Determinism: the same program with the same budget stops at the same
;;; place with the same remaining budgets.
(let ((run (lambda ()
             (kernel-load-source "(define (f n) (if (= n 0) 0 (+ 1 (f (- n 1))))) (f 1000)"
                                 (make-standard-env) 100000 100000))))
  (if (equal? (run) (run))
      (set! passed (+ passed 1))
      (report-failure "determinism" (run) (run))))

;;; Host safety: errors from kernel code never escape kernel-eval.
(let ((r (kernel-eval '(vector-ref (vector 1) 5) (make-kernel-env) 1000 1000)))
  (if (eq? (car r) 'error)
      (set! passed (+ passed 1))
      (report-failure "host errors are contained" 'error r)))

;;; Values leaving the evaluator: procedures are opaque.
(let ((r (kernel-eval '(lambda (x) x) (make-kernel-env) 1000 1000)))
  (if (and (eq? (car r) 'ok) (not (procedure? (cadr r))))
      (set! passed (+ passed 1))
      (report-failure "procedures are opaque records" 'record r)))

(newline)
(display passed) (display " passed, ")
(display failed) (display " failed") (newline)
(exit (if (= failed 0) 0 1))
