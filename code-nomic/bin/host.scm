;; The Metanomicon host: the fixed level that runs a game.
;;
;; Usage:
;;   chibi-scheme -I lib bin/host.scm new DIR SEAT... [--seed N] [--max-turns N] [--message-length N] [--rules FILE]
;;                                                   [--fuel N] [--memory N]
;;   chibi-scheme -I lib bin/host.scm resume DIR
;;
;; It speaks JSON Lines on standard input and output (see the design
;; document's Player protocol) and keeps the game in DIR:
;;   DIR/meta.scm          seats, budgets, recovery bookkeeping
;;   DIR/steps/NNNNNN.scm  one file per step: inbox, result, outbox, state
;;   DIR/record.scm        the public record: notices, speeches, votes, crises
;;   DIR/private/SEAT.scm  private notifications to one seat (never public)

(import (scheme base) (scheme write) (scheme read) (scheme file) (scheme cxr)
        (scheme process-context) (srfi 1)
        (metanomicon values) (metanomicon reader) (metanomicon printer)
        (metanomicon pretty) (metanomicon kernel) (metanomicon prelude)
        (metanomicon game) (metanomicon driver) (metanomicon json)
        (only (chibi filesystem) create-directory*))

;;; ------------------------------------------------------------------
;;; Files

(define (step-path dir n)
  (let ((s (number->string n)))
    (string-append dir "/steps/" (make-string (max 0 (- 6 (string-length s))) #\0) s ".scm")))

(define (write-forms path forms header)
  (with-output-to-file path
    (lambda ()
      (if header (begin (write-string header) (newline)))
      (for-each (lambda (f) (write-string (pretty-string f 100)) (newline) (newline))
                forms))))

(define (read-forms path) (read-all-from-string (read-text-file path)))

(define (form-ref forms key)
  (let ((f (assq key forms))) (and f (cadr f))))

;; R7RS-small cannot make directories; this is the host's one
;; Chibi-specific call.
(define (ensure-directory path) (create-directory* path))

;;; ------------------------------------------------------------------
;;; Protocol output

;; One line of input, however long. Chibi's read-line splits lines longer
;; than 8191 characters, which broke long bills sent to the simulator.
(define (read-whole-line)
  (let ((first (read-char)))
    (if (eof-object? first)
        first
        (let ((out (open-output-string)))
          (let loop ((c first))
            (cond ((or (eof-object? c) (char=? c #\newline))
                   (get-output-string out))
                  (else (write-char c out) (loop (read-char)))))))))

(define (send! alist)
  (write-string (json-write-string alist))
  (newline)
  (flush-output-port))

(define (text v) (if (string? v) v (display-value v)))

;;; ------------------------------------------------------------------
;;; Game directory state

(define game-dir #f)
(define meta '())
(define record '())        ; newest first

(define (meta-ref key) (let ((p (assq key meta))) (and p (cdr p))))
(define (meta-set! key v) (set! meta (sset meta key v)))

(define (save-meta!)
  (write-forms (string-append game-dir "/meta.scm") (list meta)
               ";; Metanomicon game metadata (written by the host)"))

(define (add-record! entry)
  (set! record (cons entry record))
  (write-forms (string-append game-dir "/record.scm") (reverse record)
               ";; The public record of the game"))

;; A notification to one seat is private: it goes to that seat's own
;; file, never to the public record.
(define (add-private! seat turn message)
  (let* ((folder (string-append game-dir "/private"))
         (path (string-append folder "/" (text seat) ".scm"))
         (old (if (file-exists? path) (read-forms path) '())))
    (ensure-directory folder)
    (write-forms path (append old (list (list 'notice turn message)))
                 (string-append ";; Private notifications to " (text seat)))))

;;; ------------------------------------------------------------------
;;; Queries from players

(define (query-result id ok fields)
  (send! (append (list (cons 'type "result") (cons 'id id) (cons 'ok ok)) fields)))

(define (parse-text s)
  (guard (e ((signal? e) (cons #f (signal-message e))))
    (cons #t (read-one-from-string s))))

(define (json-get msg key default)
  (let ((p (assq key msg))) (if (and p (not (eq? (cdr p) 'null))) (cdr p) default)))

(define (handle-query! d msg)
  (let ((type (json-get msg 'type ""))
        (id (json-get msg 'id 'null))
        (state (driver-state d)))
    (cond
     ((string=? type "read_state")
      (query-result id #t
                    (list (cons 'value (pretty-string (state-view state msg) 100)))))
     ((string=? type "read_rules")
      (let* ((name (json-get msg 'name #f))
             (rules (sref state 'rules))
             (chosen (if name
                         (filter (lambda (r) (eq? (car r) (string->symbol name))) rules)
                         rules)))
        (query-result id (or (not name) (pair? chosen))
                      (list (cons 'value
                                  (apply string-append
                                         (map (lambda (r)
                                                (string-append ";; " (symbol->string (car r))
                                                               ": " (caddr r) "\n"
                                                               (cadr r) "\n\n"))
                                              chosen)))))))
     ((string=? type "read_past_state")
      (let* ((n (json-get msg 'step 0))
             (path (step-path game-dir n)))
        (if (and (exact-integer? n) (<= 0 n (driver-step-number d)) (file-exists? path))
            (query-result id #t
                          (list (cons 'value (pretty-string
                                              (state-view (form-ref (read-forms path) 'state) msg)
                                              100))))
            (query-result id #f (list (cons 'error "no such step"))))))
     ((string=? type "run_scheme")
      (let ((r (run-scheme state (json-get msg 'expr "") (driver-fuel d) (driver-memory d))))
        (if (eq? (car r) 'ok)
            (query-result id #t (list (cons 'value (write-value (cadr r)))))
            (query-result id #f (list (cons 'error (crash-text r)))))))
     ((string=? type "simulate")
      (let ((bill (parse-text (json-get msg 'bill "")))
            (answers (parse-text (json-get msg 'answers "()")))
            (steps (json-get msg 'steps 6))
            (seat (string->symbol (json-get msg 'seat "simulator"))))
        (cond
         ((not (car bill)) (query-result id #f (list (cons 'error (string-append "bill: " (cdr bill))))))
         ((not (car answers)) (query-result id #f (list (cons 'error (string-append "answers: " (cdr answers))))))
         (else
          (let ((r (simulate state (cdr bill) seat (cdr answers)
                             (if (exact-integer? steps) (min steps 50) 6)
                             (driver-fuel d) (driver-memory d))))
            (if (eq? (car r) 'ok)
                (query-result id #t
                              (list (cons 'state (pretty-string (if (eq? (json-get msg 'brief #f) #t)
                                                                    (brief-simulated state (caddr r))
                                                                    (without-prelude (caddr r)))
                                                                100))
                                    (cons 'log (pretty-string (cadddr r) 100))))
                (query-result id #f
                              (list (cons 'error (string-append "crash at simulated step "
                                                                (number->string (cadr r)) ": "
                                                                (crash-text (caddr r))))
                                    (cons 'log (pretty-string (cadddr r) 100))))))))))
     (else (query-result id #f (list (cons 'error (string-append "unknown message type " type))))))))

;; What read_state and read_past_state show: one field when the query
;; names a key, otherwise the whole state, without the prelude and rule
;; source when the query asks for brief (they are most of its size).
(define (state-view state msg)
  (let ((key (json-get msg 'key #f)))
    (cond (key (sref state (string->symbol key)))
          ((eq? (json-get msg 'brief #f) #t)
           (filter (lambda (p) (not (memq (car p) '(prelude rules)))) state))
          (else state))))

(define (rule-same? a b)
  ;; rules are (name source glossary), all strings after the name
  (and (string=? (cadr a) (cadr b)) (string=? (caddr a) (caddr b))))

;; A simulated state for a brief view: no prelude, and in place of the
;; rules, the names of rules added, changed or removed since `before`.
(define (brief-simulated before after)
  (let* ((old (sref before 'rules))
         (new (sref after 'rules))
         (changed (filter (lambda (r)
                            (let ((o (assq (car r) old)))
                              (not (and o (rule-same? o r)))))
                          new))
         (removed (filter (lambda (r) (not (assq (car r) new))) old)))
    (map (lambda (p)
           (if (eq? (car p) 'rules)
               (list 'rules-changed
                     (cons 'added-or-amended (map car changed))
                     (cons 'repealed (map car removed)))
               p))
         (filter (lambda (p) (not (eq? (car p) 'prelude))) after))))

(define (without-prelude state)
  (filter (lambda (p) (not (eq? (car p) 'prelude))) state))

(define (crash-text r)
  ;; r: (crash kind message irritants)
  (string-append (symbol->string (cadr r)) ": " (caddr r)
                 (if (null? (cadddr r)) "" (string-append " " (write-value (cadddr r))))))

;;; ------------------------------------------------------------------
;;; Delivering the outbox and collecting replies

(define (deliver! d outbox)
  ;; Sends notifications and records; returns the requests.
  (let ((turn (sref (driver-state d) 'turn)))
    (let loop ((ms outbox) (requests '()))
      (if (null? ms)
          (reverse requests)
          (let ((m (car ms)))
            (case (car m)
              ((notify)
               (if (eq? (cadr m) 'all)
                   (add-record! (list 'notice (cadr m) (caddr m)))
                   (add-private! (cadr m) turn (caddr m)))
               (send! (list (cons 'type "notify") (cons 'seat (text (cadr m)))
                            (cons 'turn turn)
                            (cons 'text (text (caddr m)))))
               (loop (cdr ms) requests))
              ((record)
               (add-record! (cadr m))
               (send! (list (cons 'type "record") (cons 'turn turn)
                            (cons 'entry (write-value (cadr m)))))
               (loop (cdr ms) requests))
              ((request)
               (send! (list (cons 'type "request") (cons 'id (cadr m))
                            (cons 'seat (caddr m)) (cons 'kind (cadddr m))
                            (cons 'turn turn)
                            (cons 'body (pretty-string (list-ref m 4) 100))))
               (loop (cdr ms) (cons m requests)))
              (else (loop (cdr ms) requests))))))))

;; Reads messages until every request has a reply. Queries are answered
;; on the way. Returns the inbox, or #f at end of input.
(define (collect-replies! d requests)
  (let loop ((waiting requests) (replies '()))
    (if (null? waiting)
        (let ((ids (map cadr requests)))
          ;; inbox in request order
          (map (lambda (id) (find (lambda (r) (equal? (cadr r) id)) replies)) ids))
        (let ((line (read-whole-line)))
          (cond
           ((eof-object? line) #f)
           ((string=? line "") (loop waiting replies))
           (else
            (let ((msg (guard (e (#t #f)) (json-read-string line))))
              (cond
               ((not (and msg (list? msg) (assq 'type msg)))
                (send! (list (cons 'type "error") (cons 'message "unreadable message")))
                (loop waiting replies))
               ((equal? (json-get msg 'type "") "reply")
                (let* ((id (json-get msg 'id #f))
                       (req (find (lambda (r) (equal? (cadr r) id)) waiting)))
                  (if (not req)
                      (begin
                        (send! (list (cons 'type "error")
                                     (cons 'message "reply to no outstanding request")))
                        (loop waiting replies))
                      (let* ((raw (let ((v (json-get msg 'value "#f")))
                                    (if (string? v) v (json-write-string v))))
                             (parsed (parse-text raw))
                             (value (if (car parsed) (cdr parsed) (list 'unreadable raw))))
                        (loop (remove (lambda (r) (eq? r req)) waiting)
                              (cons (list 'reply (cadr req) (caddr req) value) replies))))))
               (else (handle-query! d msg) (loop waiting replies))))))))))

;;; ------------------------------------------------------------------
;;; The step loop

(define (save-step! d n inbox result outbox)
  (write-forms (step-path game-dir n)
               (list (list 'step n)
                     (list 'inbox inbox)
                     (list 'result result)
                     (list 'outbox outbox)
                     (list 'state (driver-state d)))
               (string-append ";; Metanomicon step " (number->string n))))

(define (save-recovery! d)
  (meta-set! 'failures (driver-failures d))
  (meta-set! 'turn-start-state (driver-turn-start d))
  (meta-set! 'last-good-state (driver-last-good d))
  (meta-set! 'step (driver-step-number d))
  (save-meta!))

(define (game-over! d reason)
  (let* ((state (driver-state d))
         (scores (let ((v (assq 'scores (or (sref state 'variables) '()))))
                   (if v (cadr v) #f))))
    (send! (list (cons 'type "game_over")
                 (cons 'reason reason)
                 (cons 'winner (or (sref state 'winner) 'null))
                 (cons 'turn (sref state 'turn))
                 (cons 'scores (write-value scores))))))

(define (run! d pending-requests)
  ;; pending-requests: requests already delivered and awaiting replies
  (let loop ((requests pending-requests))
    (let ((state (driver-state d)))
      (cond
       ((sref state 'game-over) (game-over! d "won"))
       ((> (sref state 'turn) (meta-ref 'max-turns)) (game-over! d "turn limit"))
       (else
        (let ((inbox (if (null? requests) '() (collect-replies! d requests))))
          (if inbox
              (let* ((r (driver-step! d inbox))
                     (n (driver-step-number d)))
                (if (eq? (car r) 'ok)
                    (begin
                      (save-step! d n inbox '(ok) (cadr r))
                      (save-recovery! d)
                      (loop (deliver! d (cadr r))))
                    (let ((entry (cadr r)))
                      (save-step! d n inbox (list 'crisis entry (caddr r)) '())
                      (save-recovery! d)
                      (add-record! entry)
                      (send! (list (cons 'type "crisis")
                                   (cons 'entry (write-value entry))
                                   (cons 'fallback (caddr r))))
                      (loop '()))))
              ;; end of input: the game stays resumable
              #f)))))))

;;; ------------------------------------------------------------------
;;; Starting and resuming

(define (option args name default)
  (let ((m (member name args)))
    (if (and m (pair? (cdr m))) (string->number (cadr m)) default)))

(define (string-option args name default)
  (let ((m (member name args)))
    (if (and m (pair? (cdr m))) (cadr m) default)))

;; Changes the starting value of one variable in the rules file's entries
;; (value #f: leave it as written).
(define (set-start-variable entries name value)
  (if (not value)
      entries
      (map (lambda (e)
             (if (and (eq? (car e) 'variable) (eq? (cadr e) name))
                 (cons 'variable (cons name (cons value (cdddr e))))
                 e))
           entries)))

(define (positional args)
  (let loop ((as args) (acc '()))
    (cond ((null? as) (reverse acc))
          ((and (> (string-length (car as)) 2) (string=? (substring (car as) 0 2) "--"))
           (loop (if (pair? (cdr as)) (cddr as) '()) acc))
          (else (loop (cdr as) (cons (car as) acc))))))

(define (hello! d)
  (send! (list (cons 'type "hello")
               (cons 'game game-dir)
               (cons 'seats (list->vector (map symbol->string (meta-ref 'seats))))
               (cons 'step (driver-step-number d))
               (cons 'turn (sref (driver-state d) 'turn)))))

(define (configure! d)
  (set-driver-fuel! d (meta-ref 'fuel))
  (set-driver-memory! d (meta-ref 'memory)))

(define (start-new! args)
  (let* ((pos (positional args))
         (dir (car pos))
         (seats (map string->symbol (cdr pos))))
    (if (< (length seats) 2) (error "a game needs at least two seats"))
    (if (file-exists? (string-append dir "/meta.scm"))
        (begin
          (display (string-append "There is already a game in " dir
                                  "; use resume, or choose another directory.")
                   (current-error-port))
          (newline (current-error-port))
          (exit 1)))
    (set! game-dir dir)
    (ensure-directory (string-append dir "/steps"))
    (let* ((state (initial-state seats (option args "--seed" 48151623) (prelude-source)
                                 (set-start-variable
                                  (load-rules-file
                                   (read-text-file
                                    (string-option args "--rules"
                                                   (string-append (code-nomic-home)
                                                                  "/initial-rules.scm"))))
                                  'message-length (option args "--message-length" #f))))
           (d (make-driver state)))
      (set! meta (list (cons 'seats seats)
                       (cons 'fuel (option args "--fuel" default-fuel))
                       (cons 'memory (option args "--memory" default-memory))
                       (cons 'max-turns (option args "--max-turns" 200))))
      (configure! d)
      (write-forms (step-path dir 0) (list (list 'step 0) (list 'state state))
                   ";; Metanomicon step 0: the starting state")
      (save-recovery! d)
      (add-record! (list 'game-started seats))
      (hello! d)
      (run! d '()))))

(define (resume! args)
  (let ((dir (car (positional args))))
    (set! game-dir dir)
    (set! meta (car (read-forms (string-append dir "/meta.scm"))))
    (set! record (reverse (read-forms (string-append dir "/record.scm"))))
    (let* ((n (meta-ref 'step))
           (forms (read-forms (step-path dir n)))
           (d (make-driver (form-ref forms 'state))))
      (configure! d)
      (restore-driver! d n (meta-ref 'turn-start-state) (meta-ref 'last-good-state)
                       (meta-ref 'failures))
      (hello! d)
      (let ((result (form-ref forms 'result))
            (outbox (or (form-ref forms 'outbox) '())))
        ;; re-deliver the requests that were waiting when the host stopped
        (let ((pending (if (and result (eq? (car result) 'ok))
                           (filter (lambda (m) (eq? (car m) 'request)) outbox)
                           '())))
          ;; show the waiting requests again before collecting replies
          (for-each (lambda (m) (deliver! d (list m))) pending)
          (run! d pending))))))

(let ((args (cdr (command-line))))
  (cond ((and (pair? args) (string=? (car args) "new")) (start-new! (cdr args)))
        ((and (pair? args) (string=? (car args) "resume")) (resume! (cdr args)))
        (else
         (display "usage: host.scm new DIR SEAT... | host.scm resume DIR" (current-error-port))
         (newline (current-error-port))
         (exit 2))))
