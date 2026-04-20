package com.dsa.algorithms.graph;

import com.dsa.datastructures.graph.Graph;

import java.util.ArrayList;
import java.util.List;

/**
 * Depth-First Search (DFS) graph traversal algorithm.
 *
 * <p>DFS explores a graph by going as deep as possible along each branch
 * before backtracking. It uses the call stack (recursion) to remember where
 * to backtrack to, naturally following one path to its end before exploring
 * alternatives.
 *
 * <p>Key characteristics:
 * <ul>
 *   <li>Explores one branch fully before trying another</li>
 *   <li>Naturally suited for cycle detection, topological sort, and maze solving</li>
 *   <li>Uses a visited array to avoid revisiting vertices in cyclic graphs</li>
 * </ul>
 *
 * <p>Time Complexity:  O(V + E) — every vertex and edge is examined once
 * <p>Space Complexity: O(V)     — visited array + recursion stack depth up to V
 *
 * <p>Where V = number of vertices, E = number of edges.
 */
public class DFS {

    /**
     * Performs a DFS traversal starting from {@code start}, printing each
     * visited vertex to standard output.
     *
     * <p>Only vertices reachable from {@code start} are visited. Vertices in
     * disconnected components are not visited.
     *
     * @param g     the graph to traverse; must not be null
     * @param start the starting vertex index (0-based)
     * @throws IllegalArgumentException if {@code start} is out of range
     *
     * Time Complexity:  O(V + E)
     * Space Complexity: O(V)
     */
    public static void traverse(Graph g, int start) {
        boolean[] visited = new boolean[g.getVertices()];
        System.out.print("DFS traversal from vertex " + start + ": ");
        dfsRecursive(g, start, visited);
        System.out.println();
    }

    /**
     * Performs a DFS traversal and returns the visited vertices in order.
     *
     * <p>Same algorithm as {@link #traverse(Graph, int)} but returns the
     * traversal order as a list instead of printing it. Useful for testing.
     *
     * @param g     the graph to traverse; must not be null
     * @param start the starting vertex index (0-based)
     * @return list of visited vertex indices in DFS order
     * @throws IllegalArgumentException if {@code start} is out of range
     *
     * Time Complexity:  O(V + E)
     * Space Complexity: O(V)
     */
    public static List<Integer> traverseToList(Graph g, int start) {
        boolean[] visited = new boolean[g.getVertices()];
        List<Integer> order = new ArrayList<>();
        dfsCollect(g, start, visited, order);
        return order;
    }

    // -------------------------------------------------------------------------
    // Private helpers
    // -------------------------------------------------------------------------

    /**
     * Recursive DFS helper that prints each vertex as it is first discovered.
     *
     * <p>Algorithm steps:
     * <ol>
     *   <li>Mark {@code vertex} as visited and print it.</li>
     *   <li>For each unvisited neighbor, recurse.</li>
     * </ol>
     *
     * @param g       the graph
     * @param vertex  the current vertex being explored
     * @param visited tracks which vertices have been seen
     *
     * Time Complexity:  O(degree(vertex)) per call; O(V + E) overall
     * Space Complexity: O(V) recursion depth in the worst case
     */
    private static void dfsRecursive(Graph g, int vertex, boolean[] visited) {
        // Mark and print the current vertex
        visited[vertex] = true;
        System.out.print(vertex + " ");

        // Recurse into each unvisited neighbor
        for (int neighbor : g.getNeighbors(vertex)) {
            if (!visited[neighbor]) {
                dfsRecursive(g, neighbor, visited);
            }
        }
    }

    /**
     * Recursive DFS helper that collects each vertex into {@code order}.
     *
     * @param g       the graph
     * @param vertex  the current vertex being explored
     * @param visited tracks which vertices have been seen
     * @param order   accumulates the traversal order
     */
    private static void dfsCollect(Graph g, int vertex, boolean[] visited, List<Integer> order) {
        visited[vertex] = true;
        order.add(vertex);

        for (int neighbor : g.getNeighbors(vertex)) {
            if (!visited[neighbor]) {
                dfsCollect(g, neighbor, visited, order);
            }
        }
    }
}
