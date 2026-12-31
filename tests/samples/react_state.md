# State in React with `useState`

State lets a component remember a value between renders.

## Updating state

1. `useState(0)` returns the current value and a setter.
2. Calling the setter schedules a new render.

`Counter.jsx` in a React project:

```jsx
import { useState } from "react";

export default function Counter() {
  const [count, setCount] = useState(0);
  return (
    <button onClick={() => setCount((c) => c + 1)}>
      {`Clicked ${count} times`}
    </button>
  );
}
```

**Output:** the button text changes from "Clicked 0 times" to "Clicked 1 times" after one click.

## Comments in HTML

```html
<!-- studyflow:AAAAAAAAAAA -->
<!-- this comment is only an example -->
```

## Common mistakes

- Changing `count` directly does not cause a render. Call `setCount`.

## Revision checklist

- [ ] I can explain when to use a functional update.
