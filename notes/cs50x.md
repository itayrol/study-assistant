# CS50x: Harvard's Introduction to Computer Science

## What the course covers
CS50x teaches how computers solve problems, starting in C and moving to Python, SQL and the web. Each week has a lecture and a problem set.

## Weeks in order
- Scratch: thinking in steps, loops and conditions with blocks.
- C: variables, types, functions, loops, compiling with make.
- Arrays: strings as arrays of characters, command-line arguments.
- Algorithms: searching and sorting, and how fast each one is.
- Memory: addresses, pointers, malloc and free.
- Data structures: linked lists, trees, hash tables, tries.
- Python: the same ideas with much less code.
- SQL: storing and querying data in tables.
- HTML, CSS and JavaScript: how web pages are built.
- Flask: a Python web server that serves pages and handles forms.
- Final project: something of my own.

## Big O: how running time grows
- Linear search checks items one by one: O(n).
- Binary search halves a sorted list each step: O(log n).
- Bubble sort and selection sort: O(n squared).
- Merge sort splits, sorts and merges: O(n log n).

## Memory in C
A pointer holds the address of a value. malloc asks for memory on the heap, and free gives it back. Forgetting free causes a memory leak. Reading outside an array causes bugs or crashes.

## Data structures
- Linked list: nodes that point to the next node. Easy to grow, slow to search.
- Hash table: a hash function picks a bucket, so lookups are fast on average.
- Trie: a tree of letters, good for checking words.
- Binary search tree: smaller values to the left, larger to the right.

## SQL basics
SELECT reads rows, WHERE filters them, JOIN combines tables, and INSERT, UPDATE and DELETE change data. Placeholders in queries stop SQL injection.

## What I took from it
Break a problem into small steps, test each part, and think about how the solution scales.
