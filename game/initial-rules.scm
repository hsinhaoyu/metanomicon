;;; The starting rules of Metanomicon, in the game language.
;;;
;;; This file is read by the host to build the first state; after that
;;; every rule lives in the state and can be amended. Entries:
;;;
;;;   (rule name "glossary" expr)       a procedure rule: (define name expr)
;;;   (variable name value "glossary")  (per-seat v) gives each seat v
;;;   (action name rule-name)           an entry in the action table
;;;   (protect name ...)                rules that need unanimity to change
;;;
;;; Rules are loaded in order at every step, then `rule-table` is defined.
;;; Message shapes the host understands:
;;;   outbox: (request id seat kind payload) (notify seat-or-all text) (record entry)
;;;   A notify to one seat is private: only that seat sees it, and it stays
;;;   out of the public record.
;;;   inbox:  (reply id seat value)

(variable scores (per-seat 0) "Points per player.")
(variable message-length 500 "The longest private message, in characters; longer ones are cut. 0 means no private messages: the debate follows the proposal directly.")

(protect engine-step accept?)

(action propose act-propose)
(action pass act-pass)

;;; ------------------------------------------------------------------
;;; Reading and changing the state

(rule state-ref "Reads a field of the game state."
  (lambda (state key) (alist-ref state key)))

(rule state-set "Returns the state with one field replaced."
  (lambda (state key value) (alist-set state key value)))

(rule var "Reads a variable's current value."
  (lambda (state name)
    (let ((entry (assq name (state-ref state 'variables))))
      (if entry
          (cadr entry)
          (error "no such variable" name)))))

(rule set-var "Returns the state with a variable's value replaced; its glossary entry is kept."
  (lambda (state name value)
    (let* ((vars (state-ref state 'variables))
           (entry (assq name vars)))
      (if (not entry) (error "no such variable" name))
      (state-set state 'variables
                 (alist-set vars name (list value (caddr entry)))))))

(rule rule-ref "Finds the procedure of a rule by name."
  (lambda (name)
    (let ((p (assq name rule-table)))
      (if p (cdr p) (error "no such rule" name)))))

(rule name->string "Writes a player or rule name as text."
  (lambda (x) (display->string x)))

;;; ------------------------------------------------------------------
;;; Messages

(rule ask "Makes a request to a seat. Returns the new state and the request message."
  (lambda (state seat kind payload)
    (let ((id (state-ref state 'next-request)))
      (cons (state-set state 'next-request (+ id 1))
            (list 'request id seat kind payload)))))

(rule tell "A notification to every player."
  (lambda (text) (list 'notify 'all text)))

(rule tell-seat "A private notification to one seat."
  (lambda (seat text) (list 'notify seat text)))

(rule note "An entry in the public record."
  (lambda (entry) (list 'record entry)))

(rule find-reply "The reply from a seat in the inbox, or #f."
  (lambda (inbox seat)
    (find (lambda (r) (and (pair? r) (eq? (car r) 'reply) (eq? (caddr r) seat)))
          inbox)))

(rule reply-value "The value carried by a reply."
  (lambda (reply) (cadddr reply)))

;;; ------------------------------------------------------------------
;;; Turns

(rule current-player "The player whose turn it is: seats take turns in order."
  (lambda (state)
    (let ((seats (state-ref state 'seats)))
      (list-ref seats (modulo (- (state-ref state 'turn) 1) (length seats))))))

(rule debate-order "Who debates a bill, in order: every seat once, starting after the proposer and ending with the proposer."
  (lambda (state proposer)
    (let* ((seats (state-ref state 'seats))
           (i (list-index (lambda (s) (eq? s proposer)) seats)))
      (append (drop seats (+ i 1)) (take seats (+ i 1))))))

(rule engine-step "Runs one step of a turn: from the state and the replies received, returns the new state and the messages to send."
  (lambda (state inbox)
    (let* ((phase (state-ref state 'phase))
           (name (if (pair? phase) (car phase) phase)))
      (case name
        ((start) (begin-turn state))
        ((choosing) (handle-choice state inbox))
        ((negotiating) (handle-messages state inbox))
        ((debating) (handle-speech state inbox))
        ((voting) (handle-votes state inbox))
        (else (error "unknown phase" phase))))))

(rule begin-turn "Names the current player and asks them to choose an action."
  (lambda (state)
    (let* ((player (current-player state))
           (asked (ask state player 'choose-action
                       (list (list 'turn (state-ref state 'turn))
                             (list 'actions (map car (state-ref state 'actions)))))))
      (cons (state-set (car asked) 'phase (list 'choosing player))
            (list (tell (string-append "Turn " (number->string (state-ref state 'turn))
                                       ": " (name->string player) " to act."))
                  (cdr asked))))))

(rule handle-choice "Carries out the action the current player chose. An unknown action counts as a pass."
  (lambda (state inbox)
    (let* ((player (cadr (state-ref state 'phase)))
           (reply (find-reply inbox player))
           (choice (if reply (reply-value reply) 'pass))
           (name (if (pair? choice) (car choice) choice))
           (args (if (pair? choice) (cdr choice) '()))
           (entry (assq name (state-ref state 'actions))))
      (if entry
          ((rule-ref (cdr entry)) state player args)
          (finish-turn state player #f
                       (list (note (list 'unknown-action player choice))
                             (tell (string-append (name->string player)
                                                  " chose an unknown action and passes."))))))))

(rule finish-turn "Ends the turn: scores it, checks for a winner and moves to the next turn."
  (lambda (state player passed? out)
    (let* ((state (score state player passed?))
           (champion (winner state))
           (state (state-set state 'turn (+ 1 (state-ref state 'turn))))
           (state (state-set state 'phase 'start)))
      (if champion
          (cons (state-set (state-set state 'game-over #t) 'winner champion)
                (append out
                        (list (note (list 'winner champion))
                              (tell (string-append (name->string champion) " wins!")))))
          (cons state out)))))

;;; ------------------------------------------------------------------
;;; Actions

(rule act-pass "The pass action: the turn ends with nothing proposed."
  (lambda (state player args)
    (finish-turn state player #f
                 (list (note (list 'pass player))
                       (tell (string-append (name->string player) " passes."))))))

(rule act-propose "The propose action: puts a bill on the table and asks for private messages before the debate. An invalid bill ends the turn."
  (lambda (state player args)
    (let* ((bill (if (pair? args) (car args) #f))
           (problem (bill-problem state bill player)))
      (if problem
          (finish-turn state player #f
                       (list (note (list 'invalid-bill player bill problem))
                             (tell (string-append (name->string player)
                                                  " proposed an invalid bill: " problem))))
          (let ((state (state-set (state-set state 'pending
                                             (list (cons 'bill bill) (cons 'proposer player)))
                                  'debate '())))
            (request-messages state (debate-order state player)
                            (list (note (list 'proposal player bill))
                                  (tell (string-append (name->string player)
                                                       " proposes a bill.")))))))))

;;; ------------------------------------------------------------------
;;; Private messages, debate and vote

(rule bill-payload "What a seat is shown when asked to debate or vote."
  (lambda (state)
    (let ((pending (state-ref state 'pending)))
      (list (list 'bill (alist-ref pending 'bill))
            (list 'proposer (alist-ref pending 'proposer))
            (list 'debate (state-ref state 'debate))))))

(rule message-payload "What a seat is shown when asked for a private message: the bill, who it may write to, and the length limit."
  (lambda (state seat)
    (append (bill-payload state)
            (list (list 'to (filter (lambda (s) (not (eq? s seat))) (state-ref state 'seats)))
                  (list 'limit (var state 'message-length))))))

(rule request-messages "Asks every seat at once for one private message about the bill on the table; the debate follows in the given order. With message-length 0 there are no messages and the debate starts at once."
  (lambda (state order out)
    (if (<= (var state 'message-length) 0)
        (request-speech state order out)
        (let loop ((seats (state-ref state 'seats)) (state state) (out out))
          (if (null? seats)
              (cons (state-set state 'phase (list 'negotiating order)) out)
              (let ((asked (ask state (car seats) 'message (message-payload state (car seats)))))
                (loop (cdr seats) (car asked) (append out (list (cdr asked))))))))))

(rule parse-message "Reads a private message: (to SEAT \"text\"), to another seat. Returns (seat . text), cut to message-length, or #f for silence or anything else."
  (lambda (state sender reply)
    (let ((v (and reply (reply-value reply)))
          (limit (var state 'message-length)))
      (and (list? v) (= (length v) 3) (eq? (car v) 'to)
           (memq (cadr v) (state-ref state 'seats))
           (not (eq? (cadr v) sender))
           (nonblank-string? (caddr v))
           (cons (cadr v)
                 (if (> (string-length (caddr v)) limit)
                     (substring (caddr v) 0 limit)
                     (caddr v)))))))

(rule handle-messages "Delivers each private message to its recipient alone, notes publicly who wrote to whom (not what), then opens the debate."
  (lambda (state inbox)
    (let ((order (cadr (state-ref state 'phase))))
      (let loop ((seats (state-ref state 'seats)) (out '()))
        (if (null? seats)
            (request-speech state order out)
            (let* ((sender (car seats))
                   (m (parse-message state sender (find-reply inbox sender))))
              (loop (cdr seats)
                    (if m
                        (append out
                                (list (note (list 'message sender (car m)))
                                      (tell (string-append (name->string sender)
                                                           " sends a private message to "
                                                           (name->string (car m)) "."))
                                      (tell-seat (car m)
                                                 (string-append "Private message from "
                                                                (name->string sender) ": "
                                                                (cdr m)))))
                        out))))))))

(rule request-speech "Asks the next debater for a speech, or opens the vote when everyone has spoken."
  (lambda (state remaining out)
    (if (null? remaining)
        (start-vote state out)
        (let ((asked (ask state (car remaining) 'debate (bill-payload state))))
          (cons (state-set (car asked) 'phase (list 'debating remaining))
                (append out (list (cdr asked))))))))

(rule handle-speech "Records the speech just given (a string; anything else is silence) and moves on."
  (lambda (state inbox)
    (let* ((remaining (cadr (state-ref state 'phase)))
           (speaker (car remaining))
           (reply (find-reply inbox speaker))
           (speech (and reply (string? (reply-value reply)) (reply-value reply))))
      (if speech
          (request-speech (state-set state 'debate
                                     (append (state-ref state 'debate)
                                             (list (list speaker speech))))
                          (cdr remaining)
                          (list (note (list 'speech speaker speech))
                                (tell (string-append (name->string speaker) ": " speech))))
          (request-speech state (cdr remaining) '())))))

(rule start-vote "Asks every seat to vote at once."
  (lambda (state out)
    (let loop ((seats (state-ref state 'seats)) (state state) (out out))
      (if (null? seats)
          (cons (state-set state 'phase (list 'voting)) out)
          (let ((asked (ask state (car seats) 'vote (bill-payload state))))
            (loop (cdr seats) (car asked) (append out (list (cdr asked)))))))))

(rule parse-vote "Reads a vote: yes, no, (yes \"reason\") or (no \"reason\"). Anything else counts as no. Returns (choice . reason)."
  (lambda (reply)
    (let ((v (and reply (reply-value reply))))
      (cond ((memq v '(yes no)) (cons v #f))
            ((and (pair? v) (memq (car v) '(yes no)) (pair? (cdr v)) (string? (cadr v)))
             (cons (car v) (cadr v)))
            (else (cons 'no "no valid vote"))))))

(rule handle-votes "Counts the votes. A passed bill is enacted; then the turn ends."
  (lambda (state inbox)
    (let* ((votes (map (lambda (seat) (cons seat (parse-vote (find-reply inbox seat))))
                       (state-ref state 'seats)))
           (pending (state-ref state 'pending))
           (bill (alist-ref pending 'bill))
           (proposer (alist-ref pending 'proposer))
           (passed? (accept? state bill votes))
           (out (append (map (lambda (v) (note (list 'vote (car v) (cadr v) (cddr v)))) votes)
                        (list (note (list 'result passed?))
                              (tell (if passed? "The bill passes." "The bill fails.")))))
           (state (if passed? (enact-bill state bill proposer) state)))
      (finish-turn (state-set (state-set state 'pending #f) 'debate '())
                   proposer passed? out))))

;;; ------------------------------------------------------------------
;;; Acceptance, scoring, winning

(rule bill-touches-protected? "Does the bill change a protected rule, or change protection itself?"
  (lambda (state bill)
    (let ((protected (state-ref state 'protected)))
      (any (lambda (item)
             (case (car item)
               ((add-rule amend-rule add-macro add-action repeal-rule)
                (if (memq (cadr item) protected) #t #f))
               ((protect unprotect) #t)
               (else #f)))
           (cdr bill)))))

(rule accept? "A bill passes with a simple majority of all seats; a bill that touches a protected rule needs every seat."
  (lambda (state bill votes)
    (let ((yes (length (filter (lambda (v) (eq? (cadr v) 'yes)) votes)))
          (n (length votes)))
      (if (bill-touches-protected? state bill)
          (= yes n)
          (> (* 2 yes) n)))))

(rule score "A player scores 1 point for their turn and 3 more when their bill passes."
  (lambda (state player passed?)
    (set-var state 'scores
             (alist-update (var state 'scores) player
                           (lambda (s) (+ s 1 (if passed? 3 0)))
                           0))))

(rule winner "The first player to reach 20 points wins; if several do at once, the highest score."
  (lambda (state)
    (let ((leaders (filter (lambda (p) (>= (cdr p) 20)) (var state 'scores))))
      (if (null? leaders)
          #f
          (car (car (sort leaders (lambda (a b) (> (cdr a) (cdr b))))))))))

;;; ------------------------------------------------------------------
;;; Bills

(rule nonblank-string? "Is this a string with something other than spaces in it?"
  (lambda (x)
    (and (string? x)
         (any (lambda (c) (not (char-whitespace? c))) (string->list x)))))

(rule bill-problem "Checks a bill. Returns #f if it is valid, or the reason it is not. A valid bill has an explanation and at least one item, every item is well formed, and enacting it would change the game."
  (lambda (state bill proposer)
    (cond ((not (and (pair? bill) (eq? (car bill) 'bill) (list? bill)))
           "a bill is a list that starts with bill")
          ((not (every (lambda (i) (and (pair? i) (list? i) (symbol? (car i)))) (cdr bill)))
           "every item of a bill is a list that starts with its kind")
          ((not (let ((e (assq 'explanation (cdr bill))))
                  (and e (= (length e) 2) (nonblank-string? (cadr e)))))
           "the bill needs an (explanation \"...\")")
          ((not (any (lambda (i) (not (eq? (car i) 'explanation))) (cdr bill)))
           "the bill has no items: it must change at least one thing")
          (else
           (let loop ((items (cdr bill)))
             (cond ((pair? items)
                    (or (item-problem state (car items)) (loop (cdr items))))
                   ((equal? (enact-bill state bill proposer) state)
                    "the bill changes nothing: enacting it would leave the game as it is")
                   (else #f)))))))

(rule item-problem "Checks one item of a bill. Returns #f if it is valid, or the reason it is not."
  (lambda (state item)
    (let* ((kind (car item))
           (n (length item))
           (what (name->string kind))
           (rules (state-ref state 'rules))
           (exists? (lambda () (assq (cadr item) rules))))
      (define (arity k)
        (if (= n k) #f (string-append what " takes " (number->string (- k 1)) " parts")))
      (define (named)
        (if (symbol? (cadr item)) #f (string-append what " needs a name")))
      (define (explained i)
        (if (nonblank-string? (list-ref item i)) #f
            (string-append what " needs an English explanation")))
      (case kind
        ((explanation) (arity 2))
        ((define-variable) (or (arity 4) (named) (explained 3)))
        ((add-rule add-macro add-action)
         (or (arity 4) (named) (explained 3)
             (and (exists?) (string-append "there is already a rule called "
                                           (name->string (cadr item))))))
        ((amend-rule)
         (or (arity 4) (named) (explained 3)
             (and (not (exists?)) (string-append "there is no rule called "
                                                 (name->string (cadr item))))))
        ((repeal-rule)
         (or (arity 3) (named) (explained 2)
             (and (not (exists?)) (string-append "there is no rule called "
                                                 (name->string (cadr item))))))
        ((remove-action)
         (or (arity 3) (named) (explained 2)
             (and (not (assq (cadr item) (state-ref state 'actions)))
                  (string-append "there is no action called " (name->string (cadr item))))))
        ((protect unprotect)
         (if (and (> n 1) (every symbol? (cdr item))) #f
             (string-append what " takes rule names")))
        (else (string-append "unknown kind of bill item: " what))))))

(rule set-rule "Returns the state with a rule added or replaced. Its source is stored as text."
  (lambda (state name expr glossary kind)
    (state-set state 'rules
               (alist-set (state-ref state 'rules) name
                          (if (eq? kind 'macro)
                              (list (datum->string expr) glossary 'macro)
                              (list (datum->string expr) glossary))))))

(rule enact-item "Applies one item of a passed bill to the state."
  (lambda (state item)
    (case (car item)
      ((define-variable)
       (state-set state 'variables
                  (alist-set (state-ref state 'variables) (cadr item)
                             (list (caddr item) (cadddr item)))))
      ((add-rule amend-rule)
       (set-rule state (cadr item) (caddr item) (cadddr item) 'procedure))
      ((add-macro)
       (set-rule state (cadr item) (caddr item) (cadddr item) 'macro))
      ((add-action)
       (state-set (set-rule state (cadr item) (caddr item) (cadddr item) 'procedure)
                  'actions
                  (alist-set (state-ref state 'actions) (cadr item) (cadr item))))
      ((repeal-rule)
       (state-set state 'rules
                  (remove (lambda (r) (eq? (car r) (cadr item))) (state-ref state 'rules))))
      ((remove-action)
       (state-set state 'actions
                  (remove (lambda (a) (eq? (car a) (cadr item))) (state-ref state 'actions))))
      ((protect)
       (let ((protected (state-ref state 'protected)))
         (state-set state 'protected
                    (append protected
                            (filter (lambda (r) (not (memq r protected))) (cdr item))))))
      ((unprotect)
       (state-set state 'protected
                  (remove (lambda (r) (memq r (cdr item))) (state-ref state 'protected))))
      (else state))))

(rule enact-bill "Applies every item of a passed bill, in order."
  (lambda (state bill proposer)
    (fold-left enact-item state (cdr bill))))
