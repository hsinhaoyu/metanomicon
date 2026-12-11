;; The driver: the host's step loop logic, without input or output.
;;
;; It keeps the current state, the state at the start of the current
;; turn (for rollback), and the last state whose turn completed (for
;; engine fallback). The host feeds it replies and acts on what it
;; returns; tests drive it the same way with scripted replies.

(define-library (metanomicon driver)
  (import (scheme base) (scheme cxr)
          (metanomicon printer) (metanomicon kernel) (metanomicon game))
  (export make-driver driver? driver-state driver-step-number driver-step!
          driver-fuel set-driver-fuel! driver-memory set-driver-memory!
          driver-max-steps-per-turn set-driver-max-steps-per-turn!
          driver-turn-start driver-last-good
          driver-failures set-driver-state! restore-driver!)
  (begin
    (define-record-type driver
      (%make-driver state turn-start last-good failures step-number
                    steps-in-turn fuel memory max-steps-per-turn)
      driver?
      (state driver-state set-driver-state!)
      (turn-start driver-turn-start set-driver-turn-start!)
      (last-good driver-last-good set-driver-last-good!)
      (failures driver-failures set-driver-failures!)
      (step-number driver-step-number set-driver-step-number!)
      (steps-in-turn driver-steps-in-turn set-driver-steps-in-turn!)
      (fuel driver-fuel set-driver-fuel!)
      (memory driver-memory set-driver-memory!)
      (max-steps-per-turn driver-max-steps-per-turn set-driver-max-steps-per-turn!))

    (define max-failures 3)

    ;; Used when the host resumes a saved game.
    (define (restore-driver! d step-number turn-start last-good failures)
      (set-driver-step-number! d step-number)
      (set-driver-turn-start! d turn-start)
      (set-driver-last-good! d last-good)
      (set-driver-failures! d failures))

    (define (make-driver state)
      (%make-driver state state state 0 0 0 default-fuel default-memory 100))

    (define (crisis-entry turn kind message irritants)
      (list 'crisis
            (cons 'turn turn)
            (cons 'kind kind)
            (cons 'message message)
            (cons 'irritants (write-value irritants))))

    ;; Runs one engine step with the given inbox.
    ;; => (ok outbox)
    ;;  | (crisis entry fallback?)   the turn was rolled back
    (define (driver-step! d inbox)
      (let* ((state (driver-state d))
             (r (run-step state inbox (driver-fuel d) (driver-memory d))))
        (set-driver-step-number! d (+ 1 (driver-step-number d)))
        (if (eq? (car r) 'ok)
            (let ((new (cadr r)) (outbox (caddr r)))
              (set-driver-steps-in-turn! d (+ 1 (driver-steps-in-turn d)))
              (cond
               ((not (eqv? (sref new 'turn) (sref state 'turn)))
                ;; a turn completed: its rules are the last good engine
                (set-driver-last-good! d (driver-turn-start d))
                (set-driver-failures! d 0)
                (set-driver-turn-start! d new)
                (set-driver-steps-in-turn! d 0)
                (set-driver-state! d new)
                (list 'ok outbox))
               ((> (driver-steps-in-turn d) (driver-max-steps-per-turn d))
                (fail! d 'too-many-steps "the turn ran too many steps" '()))
               (else
                (set-driver-state! d new)
                (list 'ok outbox))))
            (fail! d (cadr r) (caddr r) (cadddr r)))))

    (define (fail! d kind message irritants)
      (let* ((start (driver-turn-start d))
             (entry (crisis-entry (sref start 'turn) kind message irritants))
             (failures (+ 1 (driver-failures d)))
             (recovered (crisis-state start entry))
             (fallback? (>= failures max-failures))
             (recovered
              (if fallback?
                  (let ((good (driver-last-good d)))
                    (fallback-state
                     (sset recovered 'crises
                           (append (sref recovered 'crises)
                                   (list (list 'fallback
                                               (cons 'turn (sref start 'turn))
                                               (cons 'rules-from-turn (sref good 'turn))))))
                     good))
                  recovered)))
        (set-driver-failures! d (if fallback? 0 failures))
        (set-driver-state! d recovered)
        (set-driver-turn-start! d recovered)
        (set-driver-steps-in-turn! d 0)
        (list 'crisis entry fallback?)))))
