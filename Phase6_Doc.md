# Phase 6: Expanding the Execution Engine Documentation

## Overview
Phase 6 significantly extended CodeLume's AST-based execution engine to support three major categories of Python constructs: **comprehensions**, **built-in collection/string methods**, and **basic OOP (class definitions and instantiation)**. These were the most commonly encountered `UnsupportedConstructError` failures in user-submitted code.

## Implementation Details ✅

### 1. Comprehension Support (`simulator.py`) ✅
- **List Comprehensions**: `[x*2 for x in nums]` — evaluates iterable, applies expression, returns list.
- **Set Comprehensions**: `{x**2 for x in nums}` — same logic, returns a set of unique values.
- **Dict Comprehensions**: `{word: len(word) for word in words}` — evaluates key and value expressions, returns dict.
- **Generator Expressions**: `sum(x for x in nums)` — evaluated eagerly as a list for simulation purposes.
- **Filtered Comprehensions**: `[x for x in lst if x > 0]` — supports `if` filter conditions in all comprehension types.
- **Nested Comprehensions**: `[[i*j for j in range(3)] for i in range(3)]` — recursively processes generators.
- **Safety**: All comprehension iteration is capped at `MAX_LOOP_ITERATIONS = 200`.
- **Scoping**: Comprehension loop variables are isolated — outer variables are saved and restored.

### 2. Built-in Method Calls (`simulator.py`) ✅
Extended `_eval_call` to handle `ast.Attribute` calls (`obj.method(args)`), dispatching by object type:

#### List Methods
`append`, `pop`, `insert`, `remove`, `sort`, `reverse`, `extend`, `copy`, `count`, `index`, `clear`

#### Dict Methods
`get`, `keys`, `values`, `items`, `update`, `pop`, `setdefault`, `copy`, `clear`

#### String Methods
`split`, `join`, `strip`, `lstrip`, `rstrip`, `upper`, `lower`, `replace`, `startswith`, `endswith`, `find`, `count`, `format`, `title`, `capitalize`, `isdigit`, `isalpha`, `isalnum`, `isupper`, `islower`

#### Set Methods
`add`, `remove`, `discard`, `pop`, `clear`, `union`, `intersection`, `difference`, `copy`

#### New Built-in Functions
`sorted()`, `enumerate()`, `zip()`, `sum()`, `round()`, `list()`, `dict()`, `set()`, `tuple()`, `isinstance()`, `bool()`, `repr()`

### 3. Basic OOP Support (`simulator.py`) ✅
- **`ast.ClassDef` handling**: Class definitions are stored in `ctx.classes` with a snapshot listing the defined methods.
- **`_SimObject` class**: Lightweight instance representation with `class_name` and `attrs` dict. Renders as `Person(name='Alice', age=25)` in the variables panel.
- **`__init__` execution**: On instantiation (`Person("Alice", 25)`), the engine creates a `_SimObject`, binds `self`, runs the `__init__` body, and snapshots.
- **Instance method dispatch**: `person1.greet()` resolves the object, looks up the method in `ctx.classes`, binds `self`, executes the method body in a scoped context.
- **Attribute assignment**: `self.name = value` inside `__init__` or methods stores on `obj.attrs`.
- **Attribute access**: `self.name` or `person1.age` reads from `obj.attrs`.

### 4. Explainer Updates (`explainer.py`) ✅
New explanation templates added:
- **Class definitions**: `"Defining class 'Person' with methods: __init__, greet"`
- **Method calls**: `"Calling list method .append('cherry') on 'fruits'"`
- **Mutating methods**: `"fruits.append('cherry') → fruits is now ['apple', 'banana', 'cherry']"`
- **Attribute assignments**: `"Setting self.name = name"`
- **Instantiation**: `"Creating a new Person instance — running __init__"`

### 5. Complexity Analyzer Updates (`complexity.py`) ✅
- Extended `_walk_for_loops` to count `ast.ListComp`, `ast.SetComp`, `ast.DictComp`, and `ast.GeneratorExp` as loop-equivalent nodes that increase nesting depth.
- A comprehension inside a `for` loop → `O(n²)`
- A comprehension inside another comprehension → `O(n²)`

## Architectural Decisions
- **No `eval()`/`exec()`**: All new constructs are simulated via AST walking, maintaining the security model.
- **`_SimObject` is intentionally simple**: Only instance attributes via `self.attr` are supported. Class variables, inheritance, special methods (`__str__`, `__eq__`), and decorators are explicitly out of scope.
- **Comprehension variables are scoped**: Saves and restores `ctx.variables` so loop variables don't leak into the outer scope — matching Python 3 semantics.
- **Method dispatch by type**: `_eval_method_call` checks `isinstance(obj, list/dict/str/set/_SimObject)` to dispatch, rather than using Python's `getattr`, maintaining full control over which methods are allowed.
- **Safe deep copy**: Added `_safe_deepcopy` utility that converts `_SimObject` instances to their `repr()` string in snapshots, preventing serialization issues with JSON.

## Explicitly Out of Scope
The following constructs still raise `UnsupportedConstructError` with a clear error message:
- Multiple inheritance, `super()`
- Class variables (only instance variables supported)
- `__str__`, `__repr__`, `__eq__` overrides
- Decorators (`@property`, `@staticmethod`, `@classmethod`)
- `try / except / finally`
- `with` statements
- `lambda` expressions
- `*args` / `**kwargs`

## Test Results ✅

| # | Test Case | Result | Steps | Output |
|---|-----------|--------|-------|--------|
| 1 | List comprehension | ✅ Pass | 3 | `[2, 4, 6, 8]` |
| 2 | Set comprehension | ✅ Pass | 3 | `{1, 4, 9, 16, 25}` |
| 3 | Dict comprehension | ✅ Pass | 3 | `{'apple': 5, 'banana': 6, 'cherry': 6}` |
| 4 | List methods (append/pop) | ✅ Pass | 4 | `['apple', 'banana']` |
| 5 | String methods (split) | ✅ Pass | 3 | `['Python', 'is', 'fun']` |
| 6 | Basic OOP (class + methods) | ✅ Pass | 6 | `Hi, I'm Alice and I'm 25 years old.` |
| 7 | Filtered comprehension | ✅ Pass | 2 | `[0, 2, 4, 6, 8]` |
| 8 | Nested comprehension (O(n²)) | ✅ Pass | 2 | `[[0, 0, 0], [0, 1, 2], [0, 2, 4]]` |
| 9 | Bubble sort (tuple swap) | ✅ Pass | 68 | `[11, 12, 22, 25, 34, 64, 90]` |
| 10 | Full user code (all features) | ✅ Pass | 25 | All 5 outputs correct |
