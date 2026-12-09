;;; The prelude: standard procedures written in the game language.
;;;
;;; Everything here could be redefined by a law. In the game, this file
;;; is copied into the state and evaluated fresh at every step, before
;;; the engine and the laws.

(define (not x) (if x #f #t))

(define (boolean=? a b) (eq? (not a) (not b)))

;; map and for-each over one or more lists; stop at the shortest.
(define (map f l . ls)
  (if (null? ls)
      (let loop ((l l) (acc '()))
        (if (pair? l)
            (loop (cdr l) (cons (f (car l)) acc))
            (reverse acc)))
      (let loop ((ls (cons l ls)) (acc '()))
        (if (any null? ls)
            (reverse acc)
            (loop (map1 cdr ls) (cons (apply f (map1 car ls)) acc))))))

(define (map1 f l)
  (let loop ((l l) (acc '()))
    (if (pair? l)
        (loop (cdr l) (cons (f (car l)) acc))
        (reverse acc))))

(define (for-each f l . ls)
  (if (null? ls)
      (let loop ((l l))
        (when (pair? l)
          (f (car l))
          (loop (cdr l))))
      (let loop ((ls (cons l ls)))
        (unless (any null? ls)
          (apply f (map1 car ls))
          (loop (map1 cdr ls))))))

(define (filter keep? l)
  (let loop ((l l) (acc '()))
    (cond ((null? l) (reverse acc))
          ((keep? (car l)) (loop (cdr l) (cons (car l) acc)))
          (else (loop (cdr l) acc)))))

(define (remove drop? l)
  (filter (lambda (x) (not (drop? x))) l))

(define (fold-left f acc l)
  (if (null? l) acc (fold-left f (f acc (car l)) (cdr l))))

(define (fold-right f acc l)
  (fold-left (lambda (a x) (f x a)) acc (reverse l)))

(define (reduce f default l)
  (if (null? l) default (fold-left f (car l) (cdr l))))

(define (append-map f l) (apply append (map f l)))

(define (any pred l)
  (and (pair? l)
       (or (pred (car l)) (any pred (cdr l)))))

(define (every pred l)
  (or (null? l)
      (and (pred (car l)) (every pred (cdr l)))))

(define (find pred l)
  (cond ((null? l) #f)
        ((pred (car l)) (car l))
        (else (find pred (cdr l)))))

(define (list-index pred l)
  (let loop ((l l) (i 0))
    (cond ((null? l) #f)
          ((pred (car l)) i)
          (else (loop (cdr l) (+ i 1))))))

(define (member x l . same?)
  (let ((same? (if (null? same?) equal? (car same?))))
    (let loop ((l l))
      (cond ((null? l) #f)
            ((same? x (car l)) l)
            (else (loop (cdr l)))))))

(define (assoc x l . same?)
  (let ((same? (if (null? same?) equal? (car same?))))
    (let loop ((l l))
      (cond ((null? l) #f)
            ((same? x (caar l)) (car l))
            (else (loop (cdr l)))))))

(define (delete x l) (remove (lambda (y) (equal? x y)) l))

(define (last-pair l) (if (pair? (cdr l)) (last-pair (cdr l)) l))

(define (last l) (car (last-pair l)))

(define (list-copy l) (map1 (lambda (x) x) l))

(define (make-list n . fill)
  (let ((fill (if (null? fill) #f (car fill))))
    (let loop ((n n) (acc '()))
      (if (<= n 0) acc (loop (- n 1) (cons fill acc))))))

(define (iota n . start)
  (let ((start (if (null? start) 0 (car start))))
    (let loop ((i (- n 1)) (acc '()))
      (if (< i 0) acc (loop (- i 1) (cons (+ start i) acc))))))

(define (take l n)
  (if (or (= n 0) (null? l)) '() (cons (car l) (take (cdr l) (- n 1)))))

(define (drop l n)
  (if (or (= n 0) (null? l)) l (drop (cdr l) (- n 1))))

;; Stable merge sort.
(define (sort l less?)
  (define (merge a b)
    (let loop ((a a) (b b) (acc '()))
      (cond ((null? a) (append (reverse acc) b))
            ((null? b) (append (reverse acc) a))
            ((less? (car b) (car a)) (loop a (cdr b) (cons (car b) acc)))
            (else (loop (cdr a) b (cons (car a) acc))))))
  (let ((n (length l)))
    (if (< n 2)
        l
        (let ((half (quotient n 2)))
          (merge (sort (take l half) less?)
                 (sort (drop l half) less?))))))

(define (vector-map f v) (list->vector (map f (vector->list v))))

(define (vector-for-each f v) (for-each f (vector->list v)))

;; Functional association-list helpers, used throughout the engine.
(define (alist-ref alist key . default)
  (let ((p (assoc key alist)))
    (cond (p (cdr p))
          ((null? default) #f)
          (else (car default)))))

;; Replaces the entry for key in place, or adds it at the end.
(define (alist-set alist key value)
  (let loop ((l alist) (acc '()))
    (cond ((null? l) (reverse (cons (cons key value) acc)))
          ((equal? (caar l) key)
           (append (reverse (cons (cons key value) acc)) (cdr l)))
          (else (loop (cdr l) (cons (car l) acc))))))

(define (alist-update alist key f . default)
  (alist-set alist key
             (f (apply alist-ref alist key default))))

(define (string-join strings sep)
  (if (null? strings)
      ""
      (fold-left (lambda (acc s) (string-append acc sep s))
                 (car strings) (cdr strings))))
