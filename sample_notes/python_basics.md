# Python Basics

## Lists and Tuples
A list is an ordered, mutable collection written with square brackets, for example [1, 2, 3]. You can add items with append() and remove them with remove() or pop().

A tuple is an ordered, immutable collection written with parentheses, for example (1, 2, 3). Because tuples cannot be changed after creation, they can be used as dictionary keys, while lists cannot.

## Dictionaries
A dictionary stores key-value pairs, for example {"name": "Asha", "age": 21}. Keys must be immutable and unique. Looking up a value by key is very fast on average, O(1), because dictionaries are implemented as hash tables.

## List Comprehensions
A list comprehension builds a new list in one line: [x * x for x in range(5)] gives [0, 1, 4, 9, 16]. You can add a condition: [x for x in nums if x % 2 == 0] keeps only even numbers. Comprehensions are usually faster and more readable than an equivalent for loop with append().
