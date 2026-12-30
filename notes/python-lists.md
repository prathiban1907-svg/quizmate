# Python lists

A list holds several values in order, inside square brackets: `marks = [72, 85, 64]`. The values can be of
different types, and the same value can appear more than once.

## Positions start at 0

Each value in a list has a position, called its index. The first value is at index 0, so `marks[0]` is 72 and
`marks[2]` is 64. A negative index counts from the end: `marks[-1]` is the last value. Asking for an index that does
not exist, such as `marks[3]` in a list of three values, stops the program with an IndexError.

## Changing a list

Lists are mutable, which means they can be changed after they are made. `marks.append(90)` adds one value at the
end. `marks.extend([55, 61])` adds every value from another list. `marks.insert(0, 99)` puts a value at a given
position, and `marks.remove(64)` deletes the first value equal to 64. `marks.pop()` removes the last value and returns
it.

## Slices and length

A slice takes part of a list: `marks[1:3]` gives the values at index 1 and 2, because the end position is not
included. The built-in function `len(marks)` gives the number of values in the list.

## Sorting

`marks.sort()` sorts the list itself and returns None. `sorted(marks)` returns a new sorted list and leaves the
original list unchanged. Both sort from the smallest value to the largest unless you pass `reverse=True`.

## Lists and tuples

A tuple looks like a list but uses round brackets, such as `(3, 4)`. Tuples are immutable: once made, they cannot be
changed. Use a tuple for values that belong together and should not change, such as a pair of coordinates.
