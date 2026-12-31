(ns words)

;; The longest word of a text. nil for a blank text.
(defn longest [text]
  (first (sort-by count (re-seq #"\S+" text)))
