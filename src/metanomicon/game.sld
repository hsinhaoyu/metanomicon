;; The game core: pure functions over game states, no input or output.
;;
;; - initial-state builds the first state from the starting rules.
;; - run-step builds the world from a state and runs one engine step.
;; - simulate and run-scheme answer players' inspection queries on
;;   copies of the state.
;; - crisis-state and fallback-state are the host's recovery moves.
;;
;; Results are tagged lists: (ok ...) or (crash kind message irritants),
;; where kind is error, out-of-fuel, out-of-memory or bad-result.

(define-library (metanomicon game)
  (import (scheme base) (scheme cxr)
          (metanomicon values) (metanomicon reader) (metanomicon printer)
          (metanomicon pretty) (metanomicon kernel))
  (export initial-state run-step simulate run-scheme
          crisis-state fallback-state
          sref sset pure-data? rule-width
          load-rules-file)
  (begin
    (define rule-width 78)

    ;; ------------------------------------------------------------------
    ;; Host-side alist helpers (the host's own view of the state)

    (define (sref state key)
      (let ((p (assq key state))) (and p (cdr p))))

    (define (sset state key value)
      (let loop ((l state) (acc '()))
        (cond ((null? l) (reverse (cons (cons key value) acc)))
              ((eq? (caar l) key)
               (append (reverse (cons (cons key value) acc)) (cdr l)))
              (else (loop (cdr l) (cons (car l) acc))))))

    ;; Is v plain data (no procedures, macros or markers)? Iterative.
    (define (pure-data? v)
      (let loop ((stack (list v)))
        (if (null? stack)
            #t
            (let ((x (car stack)) (rest (cdr stack)))
              (cond ((pair? x) (loop (cons (car x) (cons (cdr x) rest))))
                    ((vector? x) (loop (append (vector->list x) rest)))
                    ((or (number? x) (string? x) (symbol? x) (char? x)
                         (boolean? x) (null? x))
                     (loop rest))
                    (else #f))))))

    ;; ------------------------------------------------------------------
    ;; The starting state

    (define (load-rules-file text)
      (read-all-from-string text))

    (define (expand-value value seats)
      (if (and (pair? value) (eq? (car value) 'per-seat))
          (map (lambda (s) (cons s (cadr value))) seats)
          value))

    ;; entries: the data read from game/initial-rules.scm
    (define (initial-state seats seed prelude-source entries)
      (let loop ((es entries) (rules '()) (vars '()) (protected '()) (actions '()))
        (if (pair? es)
            (let ((e (car es)))
              (case (car e)
                ((rule)
                 (loop (cdr es)
                       (cons (list (cadr e) (pretty-string (cadddr e) rule-width) (caddr e))
                             rules)
                       vars protected actions))
                ((variable)
                 (loop (cdr es) rules
                       (cons (list (cadr e) (expand-value (caddr e) seats) (cadddr e)) vars)
                       protected actions))
                ((protect)
                 (loop (cdr es) rules vars (append protected (cdr e)) actions))
                ((action)
                 (loop (cdr es) rules vars protected
                       (cons (cons (cadr e) (caddr e)) actions)))
                (else (error "unknown entry in the rules file" e))))
            (list (cons 'turn 1)
                  (cons 'seats seats)
                  (cons 'phase 'start)
                  (cons 'next-request 1)
                  (cons 'prelude prelude-source)
                  (cons 'rules (reverse rules))
                  (cons 'variables (reverse vars))
                  (cons 'protected protected)
                  (cons 'actions (reverse actions))
                  (cons 'pending #f)
                  (cons 'debate '())
                  (cons 'crises '())
                  (cons 'seed seed)
                  (cons 'game-over #f)
                  (cons 'winner #f)))))

    ;; ------------------------------------------------------------------
    ;; Building the world

    (define (crash kind message irritants) (list 'crash kind message irritants))

    (define (result->crash r)
      (case (car r)
        ((error) (crash 'error (cadr r) (caddr r)))
        (else (crash (car r) (symbol->string (car r)) '()))))

    ;; Evaluates forms one after another, threading the budget.
    ;; => (ok value fuel memory) or a crash
    (define (eval-all forms env fuel memory)
      (let loop ((forms forms) (value unspecified) (fuel fuel) (memory memory))
        (if (null? forms)
            (list 'ok value fuel memory)
            (let ((r (kernel-eval (car forms) env fuel memory)))
              (if (eq? (car r) 'ok)
                  (loop (cdr forms) (cadr r) (caddr r) (cadddr r))
                  (result->crash r))))))

    (define (read-source text what)
      (guard (e ((signal? e) (cons #f (string-append what ": " (signal-message e)))))
        (cons #t (read-one-from-string text))))

    ;; The prelude, every rule in order, then rule-table.
    ;; => (ok env fuel memory) or a crash
    (define (build-world state fuel memory)
      (let ((env (make-kernel-env))
            (prelude (sref state 'prelude))
            (rules (sref state 'rules)))
        (if (not (and (string? prelude) (list? rules)))
            (crash 'bad-result "the state has no prelude or rules" '())
            (let ((p (kernel-load-source prelude env fuel memory)))
              (if (not (eq? (car p) 'ok))
                  (result->crash p)
                  (let loop ((rs rules) (forms '()) (names '()))
                    (cond
                     ((pair? rs)
                      (let ((r (car rs)))
                        (if (not (and (pair? r) (symbol? (car r)) (pair? (cdr r))
                                      (string? (cadr r))))
                            (crash 'bad-result "malformed rule entry" (list r))
                            (let ((src (read-source (cadr r)
                                                    (string-append "rule "
                                                                   (symbol->string (car r))))))
                              (if (not (car src))
                                  (crash 'error (cdr src) '())
                                  (let ((macro? (and (pair? (cddr r)) (pair? (cdddr r))
                                                     (eq? (cadddr r) 'macro))))
                                    (loop (cdr rs)
                                          (cons (list (if macro? 'define-macro 'define)
                                                      (car r) (cdr src))
                                                forms)
                                          (if macro? names (cons (car r) names)))))))))
                     (else
                      (let* ((table (list 'define 'rule-table
                                          (cons 'list
                                                (map (lambda (n) (list 'cons (list 'quote n) n))
                                                     (reverse names)))))
                             (r (eval-all (reverse (cons table forms)) env
                                          (caddr p) (cadddr p))))
                        (if (eq? (car r) 'ok)
                            (list 'ok env (caddr r) (cadddr r))
                            r))))))))))

    ;; ------------------------------------------------------------------
    ;; One engine step

    (define (valid-state? s)
      (and (list? s)
           (every-pair? s)
           (exact-integer? (sref s 'turn))
           (let ((seats (sref s 'seats)))
             (and (list? seats) (pair? seats) (every-symbol? seats)))
           (assq 'phase s)
           (list? (sref s 'crises))))

    ;; Iterative: the host must not recurse over game-sized data.
    (define (all? ok? l)
      (let loop ((l l))
        (or (null? l) (and (ok? (car l)) (loop (cdr l))))))

    (define (every-pair? l)
      (all? (lambda (x) (and (pair? x) (symbol? (car x)))) l))

    (define (every-symbol? l) (all? symbol? l))

    (define (valid-message? m)
      (and (pair? m) (list? m)
           (case (car m)
             ((request) (and (= (length m) 5) (symbol? (caddr m)) (symbol? (cadddr m))))
             ((notify) (= (length m) 3))
             ((record) (= (length m) 2))
             (else #f))))

    ;; Rules whose source changed in this step are re-stored
    ;; pretty-printed. Same datum, readable text.
    (define (normalize-rules old new)
      (let ((old-rules (or (sref old 'rules) '()))
            (new-rules (sref new 'rules)))
        (if (not (list? new-rules))
            new
            (sset new 'rules
                  (map (lambda (r)
                         (let ((before (assq (car r) old-rules)))
                           (if (and (pair? r) (pair? (cdr r)) (string? (cadr r))
                                    (not (and before (equal? (cadr before) (cadr r)))))
                               (let ((src (read-source (cadr r) "")))
                                 (if (car src)
                                     (cons (car r)
                                           (cons (pretty-string (cdr src) rule-width)
                                                 (cddr r)))
                                     r))
                               r)))
                       new-rules)))))

    ;; Runs (expr) in the world of the state, then checks that it returned
    ;; (new-state . outbox). => (ok new-state outbox) or a crash
    (define (step-with world-state expr fuel memory)
      (let ((w (build-world world-state fuel memory)))
        (if (not (eq? (car w) 'ok))
            w
            (let ((r (kernel-eval expr (cadr w) (caddr w) (cadddr w))))
              (if (not (eq? (car r) 'ok))
                  (result->crash r)
                  (let ((v (cadr r)))
                    (cond
                     ((not (pair? v))
                      (crash 'bad-result "the engine must return (new-state . outbox)" '()))
                     ((not (pure-data? v))
                      (crash 'bad-result "the engine returned something that is not data" '()))
                     ((not (valid-state? (car v)))
                      (crash 'bad-result "the new state lacks turn, seats, phase or crises" '()))
                     ((not (and (list? (cdr v)) (every-message? (cdr v))))
                      (crash 'bad-result "the outbox has a malformed message" '()))
                     (else
                      (list 'ok (normalize-rules world-state (car v)) (cdr v))))))))))

    (define (every-message? l) (all? valid-message? l))

    ;; => (ok new-state outbox) or (crash kind message irritants)
    (define (run-step state inbox fuel memory)
      (step-with state
                 (list 'engine-step (list 'quote state) (list 'quote inbox))
                 fuel memory))

    ;; ------------------------------------------------------------------
    ;; Inspection

    ;; answers: list of (seat kind value); seat may be * for any seat.
    (define (hypothetical-answer answers seat kind)
      (let loop ((as answers))
        (cond ((null? as)
               (case kind
                 ((choose-action) 'pass)
                 ((vote) 'no)
                 (else #f)))
              ((and (pair? (car as)) (list? (car as)) (= (length (car as)) 3)
                    (or (eq? (caar as) seat) (eq? (caar as) '*))
                    (eq? (cadar as) kind))
               (caddr (car as)))
              (else (loop (cdr as))))))

    (define (answer-requests outbox answers)
      (let loop ((ms outbox) (acc '()))
        (cond ((null? ms) (reverse acc))
              ((eq? (caar ms) 'request)
               (let ((m (car ms)))
                 (loop (cdr ms)
                       (cons (list 'reply (cadr m) (caddr m)
                                   (hypothetical-answer answers (caddr m) (cadddr m)))
                             acc))))
              (else (loop (cdr ms) acc)))))

    ;; Enacts the bill on a copy of the state with the engine's own
    ;; enact-bill, as if it had passed and the next turn were starting,
    ;; then runs up to `steps` engine steps answering requests from
    ;; `answers`. => (ok enacted-state final-state log) or
    ;; (crash-at n crash log), where log is a list of (step-number outbox).
    (define (simulate state bill proposer answers steps fuel memory)
      (let ((e (step-with state
                          (list 'cons
                                (list 'enact-bill (list 'quote state) (list 'quote bill)
                                      (list 'quote proposer))
                                ''())
                          fuel memory)))
        (if (not (eq? (car e) 'ok))
            (list 'crash-at 0 e '())
            (let* ((enacted (cadr e))
                   (start (sset (sset (sset (sset enacted 'phase 'start)
                                            'pending #f)
                                      'debate '())
                                'turn (+ 1 (sref enacted 'turn)))))
              (let loop ((s start) (inbox '()) (n 1) (log '()))
                (if (or (> n steps) (sref s 'game-over))
                    (list 'ok start s (reverse log))
                    (let ((r (run-step s inbox fuel memory)))
                      (if (eq? (car r) 'ok)
                          (loop (cadr r) (answer-requests (caddr r) answers) (+ n 1)
                                (cons (list n (caddr r)) log))
                          (list 'crash-at n r (reverse log))))))))))

    ;; Evaluates the forms in source in the world of the state, with
    ;; `state` bound to it. => (ok value) or a crash
    (define (run-scheme state source fuel memory)
      (let ((forms (guard (e ((signal? e) (cons #f (signal-message e))))
                     (cons #t (read-all-from-string source)))))
        (if (not (car forms))
            (crash 'error (string-append "read error: " (cdr forms)) '())
            (let ((w (build-world state fuel memory)))
              (if (not (eq? (car w) 'ok))
                  w
                  (let ((r (eval-all (cons (list 'define 'state (list 'quote state))
                                           (cdr forms))
                                     (cadr w) (caddr w) (cadddr w))))
                    (if (eq? (car r) 'ok)
                        (list 'ok (cadr r))
                        r)))))))

    ;; ------------------------------------------------------------------
    ;; Recovery

    ;; The turn rolled back: start the next seat's turn from the state at
    ;; the start of the failed turn, with the crisis on record.
    (define (crisis-state turn-start entry)
      (sset (sset (sset turn-start 'crises (append (sref turn-start 'crises) (list entry)))
                  'turn (+ 1 (sref turn-start 'turn)))
            'phase 'start))

    ;; Restores the prelude and rules from the last turn that completed.
    (define (fallback-state state good)
      (sset (sset state 'prelude (sref good 'prelude))
            'rules (sref good 'rules)))))
