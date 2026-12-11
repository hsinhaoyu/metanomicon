;; Values that exist only inside the kernel evaluator.
;;
;; Game data (numbers, booleans, symbols, strings, characters, pairs,
;; the empty list and vectors) are represented by the host's own data.
;; Everything else -- procedures, continuations, macros and the two
;; marker values -- is an opaque record, so the host can never mistake
;; game code for its own and game code can never call host procedures.

(define-library (metanomicon values)
  (import (scheme base))
  (export make-closure closure? closure-params closure-body closure-env
          closure-name set-closure-name!
          make-primitive primitive? primitive-name primitive-min
          primitive-max primitive-cps? primitive-proc
          make-kont kont? kont-k
          make-macro macro? macro-proc
          unspecified unspecified? unassigned unassigned?
          game-procedure?
          make-signal signal? signal-kind signal-message signal-irritants)
  (begin
    ;; A procedure written in the game language.
    (define-record-type closure
      (make-closure params body env name)
      closure?
      (params closure-params)
      (body closure-body)
      (env closure-env)
      (name closure-name set-closure-name!))

    ;; A procedure supplied by the kernel. min/max are the arity bounds
    ;; (max #f = any number). A cps primitive receives (args k) and is
    ;; responsible for calling k itself; that is how apply, call/cc and
    ;; error are written.
    (define-record-type primitive
      (make-primitive name min max cps? proc)
      primitive?
      (name primitive-name)
      (min primitive-min)
      (max primitive-max)
      (cps? primitive-cps?)
      (proc primitive-proc))

    ;; A continuation captured by call/cc.
    (define-record-type kont
      (make-kont k)
      kont?
      (k kont-k))

    ;; A macro: a game procedure from code to code.
    (define-record-type macro
      (make-macro proc)
      macro?
      (proc macro-proc))

    (define-record-type marker
      (make-marker name)
      marker?
      (name marker-name))

    ;; Returned by forms that have no useful value.
    (define unspecified (make-marker 'unspecified))
    (define (unspecified? x) (eq? x unspecified))

    ;; Held by letrec variables before their initialiser has run.
    (define unassigned (make-marker 'unassigned))
    (define (unassigned? x) (eq? x unassigned))

    (define (game-procedure? x)
      (or (closure? x) (primitive? x) (kont? x)))

    ;; Raised (with the host's raise) to stop an evaluation.
    ;; kind is one of: error, out-of-fuel, out-of-memory.
    (define-record-type signal
      (make-signal kind message irritants)
      signal?
      (kind signal-kind)
      (message signal-message)
      (irritants signal-irritants))))
