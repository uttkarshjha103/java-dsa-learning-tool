package com.dsa.examples;

import com.dsa.algorithms.graph.BFS;
import com.dsa.algorithms.graph.DFS;
import com.dsa.algorithms.graph.Dijkstra;
import com.dsa.datastructures.graph.Graph;
import com.dsa.datastructures.graph.WeightedGraph;

import java.util.List;

/**
 * Demonstrates BFS, DFS, and Dijkstra's algorithm on example graphs.
 *
 * <p>Key takeaways shown by this demo:
 * <ul>
 *   <li>BFS explores level by level — great for shortest hop-count paths</li>
 *   <li>DFS explores depth-first — great for cycle detection and path finding</li>
 *   <li>BFS and DFS visit the same vertices but in different orders</li>
 *   <li>Dijkstra finds minimum-weight paths in weighted graphs</li>
 * </ul>
 *
 * <p>Run with:
 * <pre>
 *   javac -d bin src/main/java/com/dsa/**&#47;*.java
 *   java -cp bin com.dsa.examples.GraphDemo
 * </pre>
 */
public class GraphDemo {

    public static void main(String[] args) {
        System.out.println("╔══════════════════════════════════════════════╗");
        System.out.println("║          Graph Algorithms Demo               ║");
        System.out.println("╚══════════════════════════════════════════════╝");
        System.out.println();

        demoBfsAndDfs();
        System.out.println();
        demoDijkstra();
        System.out.println();
        complexityTable();
    }

    // -------------------------------------------------------------------------
    // BFS and DFS comparison
    // -------------------------------------------------------------------------

    private static void demoBfsAndDfs() {
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("1. BFS vs DFS Traversal Comparison  |  O(V + E)");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println();

        // Build a sample graph:
        //
        //     0
        //    / \
        //   1   2
        //  / \   \
        // 3   4   5
        //
        Graph g = new Graph(6);
        g.addEdge(0, 1);
        g.addEdge(0, 2);
        g.addEdge(1, 3);
        g.addEdge(1, 4);
        g.addEdge(2, 5);

        System.out.println("Graph structure:");
        System.out.println("      0");
        System.out.println("     / \\");
        System.out.println("    1   2");
        System.out.println("   / \\   \\");
        System.out.println("  3   4   5");
        System.out.println();
        g.display();
        System.out.println();

        // BFS traversal
        System.out.println("BFS explores level by level (closest vertices first):");
        BFS.traverse(g, 0);
        List<Integer> bfsOrder = BFS.traverseToList(g, 0);
        System.out.println("  → visits in order: " + bfsOrder);
        System.out.println("  → level 0: [0]  level 1: [1, 2]  level 2: [3, 4, 5]");
        System.out.println();

        // DFS traversal
        System.out.println("DFS explores depth-first (follows one path to its end):");
        DFS.traverse(g, 0);
        List<Integer> dfsOrder = DFS.traverseToList(g, 0);
        System.out.println("  → visits in order: " + dfsOrder);
        System.out.println("  → goes deep: 0 → 1 → 3, backtracks to 4, then 2 → 5");
        System.out.println();

        // Disconnected graph demo
        System.out.println("Disconnected graph — only reachable vertices are visited:");
        System.out.println("  Graph: [0-1-2]  [3-4]  (two separate components)");
        Graph disconnected = new Graph(5);
        disconnected.addEdge(0, 1);
        disconnected.addEdge(1, 2);
        disconnected.addEdge(3, 4);

        System.out.print("  ");
        BFS.traverse(disconnected, 0);
        System.out.println("  (vertices 3 and 4 are not reachable from 0)");
    }

    // -------------------------------------------------------------------------
    // Dijkstra's algorithm
    // -------------------------------------------------------------------------

    private static void demoDijkstra() {
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("2. Dijkstra's Shortest Path  |  O((V+E) log V)");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println();

        // Build a weighted graph:
        //
        //   0 --4-- 1 --2-- 2
        //    \             /
        //     -----7------
        //
        // Shortest 0→2: via 0→1→2 = 4+2 = 6  (not direct 0→2 = 7)
        WeightedGraph g = new WeightedGraph(5);
        g.addEdge(0, 1, 4);
        g.addEdge(0, 2, 1);
        g.addEdge(1, 3, 1);
        g.addEdge(2, 1, 2);
        g.addEdge(2, 3, 5);
        g.addEdge(3, 4, 3);

        System.out.println("Weighted graph:");
        System.out.println("  0 --4-- 1 --1-- 3 --3-- 4");
        System.out.println("  |       |       |");
        System.out.println("  1       2       5");
        System.out.println("  |       |");
        System.out.println("  2 --2---+");
        System.out.println();
        g.display();
        System.out.println();

        // Find shortest paths from vertex 0
        Dijkstra.printShortestPaths(g, 0);
        System.out.println();

        // Explain the interesting path
        int[] dist = Dijkstra.shortestPath(g, 0);
        System.out.println("Key insight: 0→3 shortest path analysis:");
        System.out.printf("  Direct via 0→1→3:   4 + 1 = 5%n");
        System.out.printf("  Via 0→2→1→3:        1 + 2 + 1 = 4%n");
        System.out.printf("  Dijkstra chose:     %d (minimum)%n", dist[3]);
        System.out.println();

        // Disconnected weighted graph
        System.out.println("Disconnected weighted graph — unreachable vertices show ∞:");
        WeightedGraph disconnected = new WeightedGraph(4);
        disconnected.addEdge(0, 1, 3);
        disconnected.addEdge(2, 3, 5);  // separate component
        Dijkstra.printShortestPaths(disconnected, 0);
    }

    // -------------------------------------------------------------------------
    // Complexity summary
    // -------------------------------------------------------------------------

    private static void complexityTable() {
        System.out.println("╔══════════════════════════════════════════════════════════════╗");
        System.out.println("║               Graph Algorithm Complexity                     ║");
        System.out.println("╠══════════════════╦═══════════════╦══════════════════════════╣");
        System.out.println("║ Algorithm        ║ Time          ║ Space                    ║");
        System.out.println("╠══════════════════╬═══════════════╬══════════════════════════╣");
        System.out.println("║ BFS              ║ O(V + E)      ║ O(V)                     ║");
        System.out.println("║ DFS              ║ O(V + E)      ║ O(V)                     ║");
        System.out.println("║ Dijkstra         ║ O((V+E) log V)║ O(V)                     ║");
        System.out.println("╚══════════════════╩═══════════════╩══════════════════════════╝");
        System.out.println();
        System.out.println("V = vertices, E = edges");
        System.out.println("BFS/DFS: use for unweighted traversal and reachability");
        System.out.println("Dijkstra: use for shortest paths in non-negative weighted graphs");
    }
}
