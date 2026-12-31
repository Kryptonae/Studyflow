# References in C++

A reference is another name for an existing object.

## Passing by reference

```cpp
#include <iostream>

void addOne(int& value) {
    value += 1;
}

int main() {
    int score = 9;
    addOne(score);
    std::cout << score << '\n';
}
```

**Output:**

```text
10
```

| Parameter | Copies the argument | Can change the caller's object |
| --- | --- | --- |
| `int value` | Yes | No |
| `int& value` | No | Yes |

## Common mistakes

- Returning a reference to a local variable leaves a dangling reference. Return by value.

## Revision checklist

- [ ] I can choose between a value and a reference parameter.
