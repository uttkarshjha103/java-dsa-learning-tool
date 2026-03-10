# Design: Java DSA Learning Tool

## 1. Architecture Overview

### 1.1 Project Structure
```
java-dsa-learning-tool/
├── src/
│   ├── main/
│   │   └── java/
│   │       └── com/
│   │           └── dsa/
│   │               ├── datastructures/
│   │               │   ├── linear/
│   │               │   │   ├── Stack.java
│   │               │   │   ├── Queue.java
│   │               │   │   ├── LinkedList.java
│   │               │   │   └── DynamicArray.java
│   │               │   ├── tree/
│   │               │   │   └── BinarySearchTree.java
│   │               │   └── graph/
│   │               │       └── Graph.java
│   │               ├── algorithms/
│   │               │   ├── sorting/
│   │               │   │   ├── BubbleSort.java
│   │               │   │   ├── MergeSort.java
│   │               │   │   └── QuickSort.java
│   │               │   ├── searching/
│   │               │   │   ├── LinearSearch.java
│   │               │   │   └── BinarySearch.java
│   │               │   └── graph/
│   │               │       ├── BFS.java
│   │               │       ├── DFS.java
│   │               │       └── Dijkstra.java
│   │               └── examples/
│   │                   ├── StackDemo.java
│   │                   ├── QueueDemo.java
│   │                   ├── BSTDemo.java
│   │                   ├── SortingDemo.java
│   │                   └── GraphDemo.java
│   └── test/
│       └── java/
│           └── com/
│               └── dsa/
│                   ├── datastructures/
│                   └── algorithms/
└── README.md
```

### 1.2 Design Principles
- **Clarity over Optimization**: Code should be easy to understand
- **Educational Comments**: Every method includes time/space complexity
- **Consistent Interface**: Similar operations across data structures
- **Demonstrable**: Each component has example usage

## 2. Component Design

### 2.1 Linear Data Structures

#### Stack
```java
public class Stack<T> {
    private Node<T> top;
    private int size;
    
    public void push(T data);      // O(1)
    public T pop();                // O(1)
    public T peek();               // O(1)
    public boolean isEmpty();      // O(1)
    public int size();             // O(1)
}
```

#### Queue
```java
public class Queue<T> {
    private Node<T> front;
    private Node<T> rear;
    private int size;
    
    public void enqueue(T data);   // O(1)
    public T dequeue();            // O(1)
    public T peek();               // O(1)
    public boolean isEmpty();      // O(1)
    public int size();             // O(1)
}
```

#### LinkedList
```java
public class LinkedList<T> {
    private Node<T> head;
    private int size;
    
    public void addFirst(T data);  // O(1)
    public void addLast(T data);   // O(n)
    public void remove(T data);    // O(n)
    public boolean contains(T data); // O(n)
    public void display();         // O(n)
}
```

### 2.2 Tree Structures

#### Binary Search Tree
```java
public class BinarySearchTree {
    private TreeNode root;
    
    public void insert(int value);        // O(log n) average
    public boolean search(int value);     // O(log n) average
    public void delete(int value);        // O(log n) average
    public void inorder();                // O(n)
    public void preorder();               // O(n)
    public void postorder();              // O(n)
}
```

### 2.3 Graph Structures

#### Graph
```java
public class Graph {
    private int vertices;
    private List<List<Integer>> adjList;
    
    public void addEdge(int src, int dest);
    public void removeEdge(int src, int dest);
    public List<Integer> getNeighbors(int vertex);
    public void display();
}
```

### 2.4 Sorting Algorithms

All sorting algorithms follow this pattern:
```java
public class XSort {
    public static void sort(int[] arr);
    public static void sortWithSteps(int[] arr); // Educational version with logging
}
```

Implementations:
- BubbleSort: O(n²) - Simple comparison-based sort
- MergeSort: O(n log n) - Divide and conquer
- QuickSort: O(n log n) average - Partition-based sort

### 2.5 Searching Algorithms

```java
public class LinearSearch {
    public static int search(int[] arr, int target); // O(n)
}

public class BinarySearch {
    public static int search(int[] arr, int target); // O(log n)
}
```

### 2.6 Graph Algorithms

```java
public class BFS {
    public static void traverse(Graph g, int start);
}

public class DFS {
    public static void traverse(Graph g, int start);
}

public class Dijkstra {
    public static int[] shortestPath(Graph g, int start);
}
```

## 3. Correctness Properties

### 3.1 Stack Properties
**Property 3.1.1**: Push-Pop Symmetry
- GIVEN a stack and value x
- WHEN push(x) followed by pop()
- THEN pop() returns x and stack returns to original state

**Property 3.1.2**: LIFO Ordering
- GIVEN a stack with push sequence [a, b, c]
- WHEN popping all elements
- THEN pop sequence is [c, b, a]

### 3.2 Queue Properties
**Property 3.2.1**: Enqueue-Dequeue Symmetry
- GIVEN a queue and value x
- WHEN enqueue(x) followed by dequeue()
- THEN dequeue() returns x

**Property 3.2.2**: FIFO Ordering
- GIVEN a queue with enqueue sequence [a, b, c]
- WHEN dequeuing all elements
- THEN dequeue sequence is [a, b, c]

### 3.3 BST Properties
**Property 3.3.1**: BST Invariant
- GIVEN a BST after any sequence of insert/delete operations
- WHEN traversing the tree
- THEN for every node, left subtree values < node value < right subtree values

**Property 3.3.2**: Search Correctness
- GIVEN a BST and value x
- WHEN search(x) is called after insert(x)
- THEN search returns true

### 3.4 Sorting Properties
**Property 3.4.1**: Sorted Order
- GIVEN an array and a sorting algorithm
- WHEN sort() is applied
- THEN result array is in non-decreasing order

**Property 3.4.2**: Permutation Preservation
- GIVEN an array
- WHEN sort() is applied
- THEN result contains exactly the same elements (same multiset)

### 3.5 Search Properties
**Property 3.5.1**: Search Correctness
- GIVEN an array containing value x
- WHEN search(x) is called
- THEN it returns a valid index where arr[index] == x

**Property 3.5.2**: Not Found Behavior
- GIVEN an array not containing value x
- WHEN search(x) is called
- THEN it returns -1

## 4. Testing Strategy

### 4.1 Unit Tests
- Test each data structure operation independently
- Test edge cases (empty, single element, multiple elements)
- Test error conditions (pop from empty stack, etc.)

### 4.2 Property-Based Tests
- Use JUnit with random test data generation
- Verify correctness properties hold across many inputs
- Test with various data sizes

### 4.3 Integration Tests
- Test example demos run without errors
- Verify output format is educational and clear

## 5. Documentation Standards

### 5.1 Class-Level Documentation
```java
/**
 * Implementation of a Stack data structure using linked nodes.
 * 
 * A Stack follows Last-In-First-Out (LIFO) principle.
 * 
 * Time Complexities:
 * - push: O(1)
 * - pop: O(1)
 * - peek: O(1)
 * 
 * @param <T> the type of elements in the stack
 */
```

### 5.2 Method-Level Documentation
```java
/**
 * Removes and returns the top element from the stack.
 * 
 * @return the top element
 * @throws EmptyStackException if the stack is empty
 * 
 * Time Complexity: O(1)
 * Space Complexity: O(1)
 */
```

## 6. Educational Features

### 6.1 Step-by-Step Logging
- Optional verbose mode for algorithms
- Print intermediate states during execution
- Show decision points in algorithms

### 6.2 Example Demonstrations
- Each demo class shows typical usage
- Includes comments explaining what's happening
- Shows expected output

### 6.3 README Documentation
- Overview of project structure
- How to run examples
- Brief explanation of each data structure and algorithm
- Time complexity reference table

## 7. Build and Run

### 7.1 Compilation
```bash
javac -d bin src/main/java/com/dsa/**/*.java
```

### 7.2 Running Examples
```bash
java -cp bin com.dsa.examples.StackDemo
```

### 7.3 Running Tests
```bash
# Using JUnit (if configured)
java -cp bin:junit.jar org.junit.runner.JUnitCore com.dsa.datastructures.StackTest
```

## 8. Technology Stack
- Java 11 or higher
- JUnit 5 for testing
- No external dependencies for core implementations

## 9. Success Criteria
- All data structures implement specified operations correctly
- All algorithms produce correct results
- All tests pass
- Code is well-documented with complexity analysis
- Examples run and produce clear output
- README provides clear guidance for learners
