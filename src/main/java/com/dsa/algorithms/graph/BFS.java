package com.dsa.algorithms.graph;

import com.dsa.datastructures.graph.Graph;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;

/**
 * Breadth-First Search (BFS) graph traversal algorithm.
 *
 * <p>BFS explores a graph level by level, visiting all neighbors of the
 * current vertex before moving deeper. It uses a queue (FIFO) to track
 * which vertex to visit next, ensuring that vertices closer to the start
 * are always processed first.
 *
 * <p>Key characteristics:
 * <ul>
 *   <li>Visits vertices in order of their distance (hop count) from the start</li>
 *   <li>Guarantees the shortest path (in terms of edges) in an unweighted graph</li>
 *   <li>Uses a visited array to avoid processing the same vertex twice</li>
 * </ul>
 *
 * <p>Time Complexity:  O(V + E) — every vertex and edge is examined once
 * <p>Space Complexity: O(V)     — visited array + queue hold at most V entries
 *
 * <p>Where V = number of vertices, E = number of edges.
 */
public class BFS {

    /**
     * Performs a BFS traversal starting from {@code start}, printing each
     * visited vertex to standard output.
     *
     * <p>Only vertices reachable from {@code start} are visited. Vertices in
     * disconnected components are not visited.
     *
     * <p>Algorithm steps:
     * <ol>
     *   <li>Mark {@code start} as visited and enqueue it.</li>
     *   <li>While the queue is not empty, dequeue a vertex {@code v}.</li>
     *   <li>Print {@code v}.</li>
     *   <li>For each unvisited neighbor of {@code v}, mark it visited and enqueue it.</li>
     * </ol>
     *
     * @param g     the graph to traverse; must not be null
     * @param start the starting vertex index (0-based)
     * @throws IllegalArgumentException if {@code start} is out of range
     *
     * Time Complexity:  O(V + E)
     * Space Complexity: O(V)
     */
    public static void traverse(Graph g, int start) {
        int v = g.getVertices();
        boolean[] visited = new boolean[v];
        Deque<Integer> queue = new ArrayDeque<>();

        // Step 1: seed the queue with the start vertex
        visited[start] = true;
        queue.add(start);

        System.out.print("BFS traversal from vertex " + start + ": ");

        while (!queue.isEmpty()) {
            // Step 2: dequeue the next vertex to process
            int current = queue.poll();
            System.out.print(current + " ");

            // Step 3: enqueue all unvisited neighbors
            for (int neighbor : g.getNeighbors(current)) {
                if (!visited[neighbor]) {
                    visited[neighbor] = true;   // mark before enqueue to avoid duplicates
                    queue.add(neighbor);
                }
            }
        }
        System.out.println();
    }

    /**
     * Performs a BFS traversal and returns the visited vertices in order.
     *
     * <p>Same algorithm as {@link #traverse(Graph, int)} but returns the
     * traversal order as a list instead of printing it. Useful for testing.
     *
     * @param g     the graph to traverse; must not be null
     * @param start the starting vertex index (0-based)
     * @return list of visited vertex indices in BFS order
     * @throws IllegalArgumentException if {@code start} is out of range
     *
     * Time Complexity:  O(V + E)
     * Space Complexity: O(V)
     */
    public static List<Integer> traverseToList(Graph g, int start) {
        int v = g.getVertices();
        boolean[] visited = new boolean[v];
        Deque<Integer> queue = new ArrayDeque<>();
        List<Integer> order = new ArrayList<>();

        visited[start] = true;
        queue.add(start);

        while (!queue.isEmpty()) {
            int current = queue.poll();
            order.add(current);

            for (int neighbor : g.getNeighbors(current)) {
                if (!visited[neighbor]) {
                    visited[neighbor] = true;
                    queue.add(neighbor);
                }
            }
        }
        return order;
    }
}
