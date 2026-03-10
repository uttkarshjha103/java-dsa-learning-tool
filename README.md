# Java DSA Learning Tool

An educational Java project that implements common Data Structures and Algorithms with clear documentation, examples, and demonstrations to help students learn DSA concepts.

## 🎯 Target Audience

- Students learning Data Structures and Algorithms
- Self-learners preparing for technical interviews
- Anyone wanting to understand DSA implementations in Java

## 📚 What's Included

### Data Structures
- **Linear Structures**: Stack, Queue, LinkedList, DynamicArray
- **Tree Structures**: Binary Search Tree with traversals
- **Graph Structures**: Graph with adjacency list representation

### Algorithms
- **Sorting**: Bubble Sort, Selection Sort, Insertion Sort, Merge Sort, Quick Sort
- **Searching**: Linear Search, Binary Search
- **Graph Algorithms**: BFS, DFS, Dijkstra's Shortest Path

## 🏗️ Project Structure

```
java-dsa-learning-tool/
├── src/
│   ├── main/java/com/dsa/
│   │   ├── datastructures/
│   │   │   ├── linear/      # Stack, Queue, LinkedList
│   │   │   ├── tree/        # Binary Search Tree
│   │   │   └── graph/       # Graph implementation
│   │   ├── algorithms/
│   │   │   ├── sorting/     # Sorting algorithms
│   │   │   ├── searching/   # Search algorithms
│   │   │   └── graph/       # Graph algorithms
│   │   └── examples/        # Demo classes showing usage
│   └── test/java/com/dsa/   # Unit tests
└── README.md
```

## 🚀 Getting Started

### Prerequisites
- Java 11 or higher
- JUnit 5 (for running tests)

### Compilation

Compile all source files:
```bash
javac -d bin src/main/java/com/dsa/**/*.java
```

### Running Examples

Each data structure and algorithm has a demo class showing typical usage:

```bash
# Stack demonstration
java -cp bin com.dsa.examples.StackDemo

# Queue demonstration
java -cp bin com.dsa.examples.QueueDemo

# Binary Search Tree demonstration
java -cp bin com.dsa.examples.BSTDemo

# Sorting algorithms demonstration
java -cp bin com.dsa.examples.SortingDemo

# Graph algorithms demonstration
java -cp bin com.dsa.examples.GraphDemo
```

### Running Tests

```bash
# Compile tests
javac -d bin -cp bin:junit5.jar src/test/java/com/dsa/**/*.java

# Run tests
java -cp bin:junit5.jar org.junit.platform.console.ConsoleLauncher --scan-classpath
```

## 📖 Data Structures Overview

### Stack
Last-In-First-Out (LIFO) data structure. All operations are O(1).
- `push(T data)` - Add element to top
- `pop()` - Remove and return top element
- `peek()` - View top element without removing
- `isEmpty()` - Check if stack is empty
- `size()` - Get number of elements

### Queue
First-In-First-Out (FIFO) data structure. All operations are O(1).
- `enqueue(T data)` - Add element to rear
- `dequeue()` - Remove and return front element
- `peek()` - View front element without removing
- `isEmpty()` - Check if queue is empty
- `size()` - Get number of elements

### LinkedList
Linear data structure with dynamic size.
- `addFirst(T data)` - O(1) - Add to beginning
- `addLast(T data)` - O(n) - Add to end
- `remove(T data)` - O(n) - Remove element
- `contains(T data)` - O(n) - Search for element
- `display()` - O(n) - Print all elements

### Binary Search Tree
Hierarchical structure maintaining sorted order.
- `insert(int value)` - O(log n) average - Add new node
- `search(int value)` - O(log n) average - Find value
- `delete(int value)` - O(log n) average - Remove node
- `inorder()` - O(n) - Left-Root-Right traversal
- `preorder()` - O(n) - Root-Left-Right traversal
- `postorder()` - O(n) - Left-Right-Root traversal

### Graph
Network structure with vertices and edges.
- `addEdge(int src, int dest)` - Add connection between vertices
- `removeEdge(int src, int dest)` - Remove connection
- `getNeighbors(int vertex)` - Get adjacent vertices
- `display()` - Print graph structure

## 🔍 Algorithms Overview

### Sorting Algorithms

| Algorithm | Time (Best) | Time (Average) | Time (Worst) | Space |
|-----------|-------------|----------------|--------------|-------|
| Bubble Sort | O(n) | O(n²) | O(n²) | O(1) |
| Selection Sort | O(n²) | O(n²) | O(n²) | O(1) |
| Insertion Sort | O(n) | O(n²) | O(n²) | O(1) |
| Merge Sort | O(n log n) | O(n log n) | O(n log n) | O(n) |
| Quick Sort | O(n log n) | O(n log n) | O(n²) | O(log n) |

### Searching Algorithms

| Algorithm | Time | Space | Requirements |
|-----------|------|-------|--------------|
| Linear Search | O(n) | O(1) | None |
| Binary Search | O(log n) | O(1) | Sorted array |

### Graph Algorithms

| Algorithm | Time | Space | Purpose |
|-----------|------|-------|---------|
| BFS | O(V + E) | O(V) | Level-order traversal, shortest path (unweighted) |
| DFS | O(V + E) | O(V) | Path finding, cycle detection |
| Dijkstra | O((V + E) log V) | O(V) | Shortest path (weighted, non-negative) |

*V = vertices, E = edges*

## 💡 Educational Features

- **Clear Documentation**: Every class and method includes JavaDoc comments
- **Time Complexity**: Each operation documents its computational complexity
- **Step-by-Step Examples**: Demo classes show practical usage with explanations
- **Well-Commented Code**: Key algorithm steps are explained inline
- **No External Dependencies**: Core implementations use only standard Java

## 🎓 Learning Path

1. **Start with Linear Structures**: Stack and Queue are fundamental
2. **Move to LinkedList**: Understand node-based structures
3. **Explore Trees**: BST introduces hierarchical thinking
4. **Learn Sorting**: Compare different algorithmic approaches
5. **Master Searching**: Understand trade-offs between algorithms
6. **Study Graphs**: Apply knowledge to complex structures
7. **Graph Algorithms**: See how traversal strategies work

## 🧪 Testing

All implementations include comprehensive unit tests verifying:
- Correct operation behavior
- Edge cases (empty structures, single elements)
- Error conditions
- Algorithm correctness

## 📝 Code Style

- Follows Java naming conventions
- Consistent formatting and indentation
- Descriptive variable and method names
- Comments explain "why" not just "what"
- Optimized for clarity over performance

## 🤝 Contributing

This is an educational project. Feel free to:
- Study and learn from the implementations
- Suggest improvements to clarity or documentation
- Report bugs or issues
- Add more examples or test cases

## 📄 License

This project is intended for educational purposes.

## 🔮 Future Enhancements

- GUI visualization of data structures
- Interactive step-through debugger
- Performance comparison tools
- Additional advanced structures (AVL trees, Red-Black trees, Tries)
- Dynamic programming problems

---

**Happy Learning! 🚀**
