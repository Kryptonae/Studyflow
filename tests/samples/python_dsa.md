# Binary Search in Python

The lecture explains how binary search finds a value in a sorted list by halving the search range.

## Core concepts

- **Precondition:** the list must be sorted.
- **Search range:** `low` and `high` mark the part that may still hold the target.

## Step-by-step algorithm

1. Set `low` to the first index and `high` to the last.
2. Compare the middle item with the target.
3. Discard the half that cannot contain the target.
4. Stop when the item is found or `low` passes `high`.

## Implementation

```python
def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = (low + high) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1


print(binary_search([2, 5, 8, 12, 16], 12))
print(binary_search([], 3))
```

**Output:**

```text
3
-1
```

## Comparison

| Search | Time | Needs sorted data |
| --- | --- | --- |
| Linear | O(n) | No |
| Binary | O(log n) | Yes |

## Common mistakes

- Writing `while low < high` skips a one-item range. Use `<=`.

**Extra:** Python's `bisect` module provides tested binary search helpers.

## Revision checklist

- [ ] I can explain why the list must be sorted.
- [ ] I can derive the O(log n) time complexity.
