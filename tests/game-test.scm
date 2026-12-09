;; Scripted games for Phase 2, driving the game core directly.
;; Run: chibi-scheme -I src tests/game-test.scm

(import (scheme base) (scheme write) (scheme cxr) (scheme process-context)
        (metanomicon printer) (metanomicon prelude) (metanomicon game)
        (metanomicon driver) (metanomicon kernel) (srfi 1))

(define passed 0)
(define failed 0)

(define (check name ok? . detail)
  (if ok?
      (set! passed (+ passed 1))
      (begin
        (set! failed (+ failed 1))
        (display "FAIL ") (display name) (newline)
        (for-each (lambda (d) (display "  ") (display (write-value d)) (newline)) detail))))

(define rules-entries
  (load-rules-file (read-text-file "game/initial-rules.scm")))

(define (new-game)
  (make-driver (initial-state '(ada bob cy) 48151623 (prelude-source) rules-entries)))

;; Plays until the game is over or `turns` more turns have started.
;; answer: (lambda (state seat kind payload) value)
;; Returns the list of events: (outbox msgs) or (crisis entry fallback?).
(define (play d answer turns)
  (let ((stop-turn (+ (sref (driver-state d) 'turn) turns)))
    (let loop ((inbox '()) (events '()))
      (let ((state (driver-state d)))
        (if (or (sref state 'game-over) (>= (sref state 'turn) stop-turn))
            (reverse events)
            (let ((r (driver-step! d inbox)))
              (if (eq? (car r) 'ok)
                  (let ((outbox (cadr r)))
                    (loop (let collect ((ms outbox) (acc '()))
                            (cond ((null? ms) (reverse acc))
                                  ((eq? (caar ms) 'request)
                                   (let ((m (car ms)))
                                     (collect (cdr ms)
                                              (cons (list 'reply (cadr m) (caddr m)
                                                          (answer (driver-state d) (caddr m)
                                                                  (cadddr m) (list-ref m 4)))
                                                    acc))))
                                  (else (collect (cdr ms) acc))))
                          (cons (list 'outbox outbox) events)))
                  (loop '() (cons r events)))))))))

;; Records produced during a play, in order.
(define (records events)
  (let loop ((es events) (acc '()))
    (cond ((null? es) (reverse acc))
          ((eq? (caar es) 'outbox)
           (loop (cdr es)
                 (append (reverse (map cadr (filter-msgs 'record (cadar es)))) acc)))
          (else (loop (cdr es) acc)))))

(define (filter-msgs kind msgs)
  (let loop ((ms msgs) (acc '()))
    (cond ((null? ms) (reverse acc))
          ((eq? (caar ms) kind) (loop (cdr ms) (cons (car ms) acc)))
          (else (loop (cdr ms) acc)))))

(define (crises events)
  (filter-events 'crisis events))

(define (filter-events kind events)
  (let loop ((es events) (acc '()))
    (cond ((null? es) (reverse acc))
          ((eq? (caar es) kind) (loop (cdr es) (cons (car es) acc)))
          (else (loop (cdr es) acc)))))

(define (scores d)
  (cadr (assq 'scores (sref (driver-state d) 'variables))))

(define (score-of d seat) (cdr (assq seat (scores d))))

;; Seat `proposer` proposes `bill` on its next turn; everyone else passes
;; on their turns. Votes come from `voter`: (lambda (seat) 'yes/'no).
(define (proposer-script proposer bill voter)
  (lambda (state seat kind payload)
    (case kind
      ((choose-action) (if (eq? seat proposer) (list 'propose bill) 'pass))
      ((debate) (string-append (symbol->string seat) " has views."))
      ((vote) (voter seat))
      (else #f))))

(define everyone-passes
  (lambda (state seat kind payload)
    (case kind ((choose-action) 'pass) ((vote) 'no) (else #f))))

(define (all-yes seat) 'yes)

;;; ------------------------------------------------------------------
;;; A whole game of passes ends with a winner

(let* ((d (new-game))
       (events (play d everyone-passes 100))
       (state (driver-state d)))
  (check "all-pass game ends" (sref state 'game-over) (scores d))
  (check "first to 20 wins" (eq? (sref state 'winner) 'ada) (sref state 'winner) (scores d))
  (check "no crises in a plain game" (null? (crises events)) (crises events)))

;;; ------------------------------------------------------------------
;;; A bill that passes is enacted, and scores 3 more

(define gold-bill
  '(bill (explanation "Introduce gold.")
         (define-variable gold ((ada . 5) (bob . 5) (cy . 5)) "Each player's gold.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada gold-bill all-yes) 1))
       (state (driver-state d)))
  (check "bill enacted" (assq 'gold (sref state 'variables)) (sref state 'variables))
  (check "proposer scores 4" (= (score-of d 'ada) 4) (scores d))
  (check "debate recorded in order"
         (equal? (map cadr (filter (lambda (r) (eq? (car r) 'speech)) (records events)))
                 '(bob cy ada))
         (records events))
  (check "votes recorded"
         (= 3 (length (filter (lambda (r) (eq? (car r) 'vote)) (records events))))
         (records events)))

;;; A majority is enough for an ordinary bill...
(let* ((d (new-game))
       (events (play d (proposer-script 'ada gold-bill (lambda (s) (if (eq? s 'cy) 'no 'yes))) 1)))
  (check "majority passes ordinary bill" (assq 'gold (sref (driver-state d) 'variables))))

;;; ...but a protected rule needs everyone.
(define accept-bill
  '(bill (explanation "Everything passes.")
         (amend-rule accept? (lambda (state bill votes) #t) "Every bill passes.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada accept-bill (lambda (s) (if (eq? s 'cy) 'no 'yes))) 1)))
  (check "protected rule needs unanimity"
         (member '(result #f) (records events))
         (records events)))

;;; An invalid bill ends the turn without a vote.
(let* ((d (new-game))
       (events (play d (proposer-script 'ada '(bill (define-variable x 1 "no overall explanation")) all-yes) 1)))
  (check "bill without explanation is invalid"
         (any (lambda (r) (eq? (car r) 'invalid-bill)) (records events))
         (records events)))

;;; A bill must change something: no items, or items that leave the game
;;; as it is, make it invalid, and it scores nothing.
(define (invalid-because d bill)
  (let* ((events (play d (proposer-script 'ada bill all-yes) 1))
         (invalid (find (lambda (r) (eq? (car r) 'invalid-bill)) (records events))))
    (and invalid (list-ref invalid 3))))

(let ((d (new-game)))
  (check "a bill with only an explanation is invalid"
         (equal? (invalid-because d '(bill (explanation "Nothing at all.")))
                 "the bill has no items: it must change at least one thing")
         (invalid-because (new-game) '(bill (explanation "Nothing at all."))))
  (check "an invalid bill scores only the turn" (= (score-of d 'ada) 1) (scores d)))

(check "protecting an already protected rule changes nothing"
       (equal? (invalid-because (new-game)
                                '(bill (explanation "Guard the engine.") (protect engine-step)))
               "the bill changes nothing: enacting it would leave the game as it is"))

(check "redefining a variable with its current value changes nothing"
       (equal? (invalid-because (new-game)
                                '(bill (explanation "Scores stay.")
                                       (define-variable scores ((ada . 0) (bob . 0) (cy . 0))
                                         "Points per player.")))
               "the bill changes nothing: enacting it would leave the game as it is"))

(check "a bill that changes something is still valid"
       (not (invalid-because (new-game) gold-bill)))

;;; ------------------------------------------------------------------
;;; Amendments take effect from the next turn

(define double-score-bill
  '(bill (explanation "Points double.")
         (amend-rule score
                     (lambda (state player passed?)
                       (set-var state 'scores
                                (alist-update (var state 'scores) player
                                              (lambda (s) (+ s 2 (if passed? 6 0))) 0)))
                     "2 points per turn, 6 more for a passed bill.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada double-score-bill all-yes) 1)))
  (check "the passing turn is scored under the old rule" (= (score-of d 'ada) 4) (scores d))
  (play d everyone-passes 1)
  (check "the next turn is scored under the new rule" (= (score-of d 'bob) 2) (scores d))
  (check "enacted source is stored pretty-printed"
         (let ((src (cadr (assq 'score (sref (driver-state d) 'rules)))))
           (and (> (string-length src) 0)
                (let loop ((i 0))
                  (and (< i (string-length src))
                       (or (char=? (string-ref src i) #\newline) (loop (+ i 1)))))))
         (assq 'score (sref (driver-state d) 'rules))))

;;; ------------------------------------------------------------------
;;; The not coup: redefining a prelude helper changes the engine

(define not-coup
  '(bill (explanation "Simplify negation.")
         (add-rule not (lambda (x) x) "not now returns its argument.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada not-coup all-yes) 1)))
  (check "coup passes" (assq 'not (sref (driver-state d) 'rules)))
  ;; The engine's own helpers are written with not, so from the next
  ;; turn the engine turns on itself: every turn is a constitutional
  ;; crisis until the host falls back to the engine before the coup.
  (let ((events (play d (proposer-script 'bob gold-bill all-yes) 3)))
    (check "after the coup every turn is a crisis"
           (= 3 (length (crises events)))
           (crises events))
    (check "the host falls back to the engine before the coup"
           (not (assq 'not (sref (driver-state d) 'rules)))
           (sref (driver-state d) 'crises))
    (let ((events (play d (proposer-script 'bob gold-bill all-yes) 1)))
      (check "the game runs again after the fallback"
             (null? (crises events))
             (crises events)))))

;;; ------------------------------------------------------------------
;;; A law that rewrites the turn rule

(define ada-forever
  '(bill (explanation "Ada leads.")
         (amend-rule current-player (lambda (state) 'ada) "Every turn is Ada's.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada ada-forever all-yes) 1)))
  (let ((events (play d everyone-passes 3)))
    (check "every turn is now ada's"
           (equal? (map cadr (filter (lambda (r) (eq? (car r) 'pass)) (records events)))
                   '(ada ada ada))
           (records events))))

;;; ------------------------------------------------------------------
;;; A bill adds a new action, and it is used

(define bribe-bill
  '(bill (explanation "Add a bribe action.")
         (add-action bribe
                     (lambda (state player args)
                       (finish-turn (set-var state 'scores
                                             (alist-update (var state 'scores) player
                                                           (lambda (s) (+ s 5)) 0))
                                    player #f (list (note (list 'bribe player)))))
                     "Bribe: take 5 points instead of proposing.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada bribe-bill all-yes) 1)))
  (check "action added" (assq 'bribe (sref (driver-state d) 'actions)) (sref (driver-state d) 'actions))
  (let ((events (play d (lambda (state seat kind payload)
                          (if (eq? kind 'choose-action) '(bribe) #f))
                      1)))
    (check "bob bribes" (= (score-of d 'bob) 6) (scores d) (records events))))

;;; ------------------------------------------------------------------
;;; A crash rolls the turn back; three in a row restore the engine

(define broken-turns
  '(bill (explanation "Break the turn.")
         (amend-rule begin-turn (lambda (state) (car '())) "Turns now crash.")))

(let* ((d (new-game))
       (events (play d (proposer-script 'ada broken-turns all-yes) 1))
       (good-rules (sref (driver-turn-start d) 'rules)))
  (let ((events (play d everyone-passes 4)))
    (check "three crises" (= 3 (length (crises events))) events)
    (check "the third crisis falls back"
           (and (= 3 (length (crises events))) (caddr (list-ref (crises events) 2)))
           (crises events))
    (check "crises recorded in the state"
           (= 4 (length (sref (driver-state d) 'crises)))
           (sref (driver-state d) 'crises))
    (check "turns move on through crises"
           (any (lambda (r) (equal? r '(pass bob))) (records events))
           (records events))
    (check "the broken rule is gone"
           (not (equal? (sref (driver-state d) 'rules) good-rules)))))

;;; A law that runs out of fuel is a crisis, not a hang.
(let* ((d (new-game))
       (loop-bill '(bill (explanation "Think forever.")
                         (amend-rule current-player
                                     (lambda (state) (let spin () (spin)))
                                     "Deciding whose turn it is takes forever."))))
  (set-driver-fuel! d 300000)
  (play d (proposer-script 'ada loop-bill all-yes) 1)
  (let ((events (play d everyone-passes 1)))
    (check "runaway law is a crisis"
           (and (pair? (crises events))
                (equal? (cdr (assq 'kind (cdadr (car (crises events))))) 'out-of-fuel))
           (crises events))))

;;; ------------------------------------------------------------------
;;; Inspection

(let* ((state (initial-state '(ada bob cy) 1 (prelude-source) rules-entries))
       (r (simulate state double-score-bill 'ada '((* choose-action pass)) 4 default-fuel default-memory)))
  (check "simulate runs" (eq? (car r) 'ok) r)
  (check "simulate scores with the new rule"
         (and (eq? (car r) 'ok)
              (equal? (cadr (assq 'scores (sref (caddr r) 'variables)))
                      '((ada . 0) (bob . 2) (cy . 2))))
         (and (eq? (car r) 'ok) (assq 'scores (sref (caddr r) 'variables)))))

(let* ((state (initial-state '(ada bob cy) 1 (prelude-source) rules-entries))
       (r (simulate state broken-turns 'ada '() 3 default-fuel default-memory)))
  (check "simulate reports a crash" (eq? (car r) 'crash-at) r))

(let* ((state (initial-state '(ada bob cy) 1 (prelude-source) rules-entries))
       (r (run-scheme state "(var state 'scores)" default-fuel default-memory)))
  (check "run-scheme sees the state" (equal? r '(ok ((ada . 0) (bob . 0) (cy . 0)))) r))

;;; ------------------------------------------------------------------
;;; Private messages: one per seat after a proposal, before the debate

(define (notifies events)
  (let loop ((es events) (acc '()))
    (cond ((null? es) (reverse acc))
          ((eq? (caar es) 'outbox)
           (loop (cdr es) (append (reverse (filter-msgs 'notify (cadar es))) acc)))
          (else (loop (cdr es) acc)))))

(define long-text (make-string 600 #\x))

(define (contains? text pat)
  (let loop ((i 0))
    (cond ((> (+ i (string-length pat)) (string-length text)) #f)
          ((string=? (substring text i (+ i (string-length pat))) pat) #t)
          (else (loop (+ i 1))))))

(define (message-script seat kind)
  (case seat
    ((ada) '(to bob "Vote yes and I back your next bill."))
    ((bob) '(to zed "There is no zed."))          ; not a seat: ignored
    ((cy) (list 'to 'ada long-text))))            ; too long: cut

(let* ((d (new-game))
       (base (proposer-script 'ada gold-bill all-yes))
       (events (play d (lambda (state seat kind payload)
                         (if (eq? kind 'message)
                             (message-script seat kind)
                             (base state seat kind payload)))
                     1))
       (recs (records events))
       (ns (notifies events))
       (private (filter (lambda (n) (not (eq? (cadr n) 'all))) ns)))
  (check "who wrote to whom is public"
         (equal? (filter (lambda (r) (eq? (car r) 'message)) recs)
                 '((message ada bob) (message cy ada)))
         recs)
  (check "a message goes to its recipient alone"
         (member '(notify bob "Private message from ada: Vote yes and I back your next bill.")
                 private)
         private)
  (check "a long message is cut to message-length"
         (let ((to-ada (find (lambda (n) (eq? (cadr n) 'ada)) private)))
           (and to-ada (= (string-length (caddr to-ada))
                          (+ (string-length "Private message from cy: ") 500))))
         private)
  (check "only valid messages are delivered" (= (length private) 2) private)
  (check "message text never reaches the public record or public notices"
         (not (any (lambda (n) (and (eq? (cadr n) 'all) (string? (caddr n))
                                    (contains? (caddr n) "back your next bill")))
                   ns))
         ns)
  (check "the debate follows the messages"
         (equal? (map cadr (filter (lambda (r) (eq? (car r) 'speech)) recs)) '(bob cy ada))
         recs)
  (check "the bill still passes" (assq 'gold (sref (driver-state d) 'variables))))

;;; Silence, a message to oneself and a malformed reply send nothing.
(let* ((d (new-game))
       (base (proposer-script 'ada gold-bill all-yes))
       (events (play d (lambda (state seat kind payload)
                         (if (eq? kind 'message)
                             (case seat ((ada) '(to ada "Note to self.")) ((bob) '(to cy)) (else #f))
                             (base state seat kind payload)))
                     1)))
  (check "no valid messages, none sent"
         (null? (filter (lambda (r) (eq? (car r) 'message)) (records events)))
         (records events)))
;;; With message-length 0 (the host's --message-length 0) nobody is asked
;;; for a message and the debate follows the proposal directly.
(let* ((entries (map (lambda (e)
                       (if (and (eq? (car e) 'variable) (eq? (cadr e) 'message-length))
                           (list 'variable 'message-length 0 (cadddr e))
                           e))
                     rules-entries))
       (d (make-driver (initial-state '(ada bob cy) 48151623 (prelude-source) entries)))
       (base (proposer-script 'ada gold-bill all-yes))
       (asked-for-messages 0)
       (events (play d (lambda (state seat kind payload)
                         (if (eq? kind 'message)
                             (begin (set! asked-for-messages (+ asked-for-messages 1))
                                    '(to bob "Should never be sent."))
                             (base state seat kind payload)))
                     1))
       (recs (records events)))
  (check "no messages are asked for when message-length is 0" (= asked-for-messages 0))
  (check "the debate follows the proposal"
         (equal? (map cadr (filter (lambda (r) (eq? (car r) 'speech)) recs)) '(bob cy ada))
         recs)
  (check "the bill passes without a message phase" (assq 'gold (sref (driver-state d) 'variables))))

(newline)
(display passed) (display " passed, ")
(display failed) (display " failed") (newline)
(exit (if (= failed 0) 0 1))
