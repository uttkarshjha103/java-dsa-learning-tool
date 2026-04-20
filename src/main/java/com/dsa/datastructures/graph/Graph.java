package com.dsa.datastructures.graph;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Implementation of an undirected Graph using an adjacency list representation.
 *
 * <p>Vertices are identified by integer indices in the range {@code [0, vertices-1]}.
 * Each vertex maintains a list of its neighbors. Because the graph is undirected,
 * adding an edge between {@code src} and {@code dest} automatically adds the
 * reverse edge as well.
 *
 * <p>This implementation is intentionally simple and educational. It is used as
 * the underlying graph structure for BFS, DFS, and Dijkstra's algorithm.
 *
 * <p>Time Complexities:
 * <ul>
 *   <li>addEdge:      O(1) amortized</li>
 *   <li>removeEdge:   O(degree(v)) where degree(v) is the number of neighbors</li>
 *   <li>getNeighbors: O(1)</li>
 *   <li>display:      O(V + E) where V = vertices, E = edges</li>
 * </ul>
 *
 * <p>Space Complexity: O(V + E)
 */
public class Graph {

    /** Total number of vertices in the graph. */
    private final int vertices;

    /**
     * Adjacency list: {@code adjList.get(v)} holds all neighbors of vertex {@code v}.
     */
    private final List<List<Integer>> adjList;

    // -------------------------------------------------------------------------
    // Constructor
    // -------------------------------------------------------------------------

    /**
     * Constructs an empty undirected graph with the specified number of vertices
     * and no edges.
     *
     * <p>Vertices are numbered {@code 0} through {@code vertices - 1}.
     *
     * @param vertices the number of vertices; must be &gt; 0
     * @throws IllegalArgumentException if {@code vertices} is less than 1
     *
     * Time Complexity:  O(V)
     * Space Complexity: O(V)
     */
    public Graph(int vertices) {
        if (vertices < 1) {
            throw new IllegalArgumentException("Number of vertices must be at least 1, got: " + vertices);
        }
        this.vertices = vertices;
        this.adjList = new ArrayList<>(vertices);
        for (int i = 0; i < vertices; i++) {
            adjList.add(new ArrayList<>());
        }
    }

    // -------------------------------------------------------------------------
    // Edge operations
    // -------------------------------------------------------------------------

    /**
     * Adds an undirected edge between vertex {@code src} and vertex {@code dest}.
     *
     * <p>Because the graph is undirected, both {@code dest} is added to
     * {@code src}'s neighbor list and {@code src} is added to {@code dest}'s
     * neighbor list. Duplicate edges are silently ignored.
     *
     * @param src  the source vertex index
     * @param dest the destination vertex index
     * @throws IllegalArgumentException if either vertex index is out of range
     *
     * Time Complexity:  O(degree(src)) for the duplicate check
     * Space Complexity: O(1) amortized
     */
    public void addEdge(int src, int dest) {
        validateVertex(src);
        validateVertex(dest);

        // Avoid duplicate edges
        if (!adjList.get(src).contains(dest)) {
            adjList.get(src).add(dest);
        }
        if (!adjList.get(dest).contains(src)) {
            adjList.get(dest).add(src);
        }
    }

    /**
     * Removes the undirected edge between vertex {@code src} and vertex {@code dest}.
     *
     * <p>If the edge does not exist, the graph is left unchanged (no exception
     * is thrown). Both directions of the edge are removed.
     *
     * @param src  the source vertex index
     * @param dest the destination vertex index
     * @throws IllegalArgumentException if either vertex index is out of range
     *
     * Time Complexity:  O(degree(src) + degree(dest))
     * Space Complexity: O(1)
     */
    public void removeEdge(int src, int dest) {
        validateVertex(src);
        validateVertex(dest);

        // Remove dest from src's neighbor list (and vice versa)
        adjList.get(src).remove(Integer.valueOf(dest));
        adjList.get(dest).remove(Integer.valueOf(src));
    }

    // -------------------------------------------------------------------------
    // Query
    // -------------------------------------------------------------------------

    /**
     * Returns an unmodifiable view of the neighbors of the given vertex.
     *
     * <p>The returned list contains the integer indices of all vertices directly
     * connected to {@code vertex} by an edge. Callers should not attempt to
     * modify the returned list.
     *
     * @param vertex the vertex whose neighbors are requested
     * @return an unmodifiable {@link List} of neighbor vertex indices
     * @throws IllegalArgumentException if the vertex index is out of range
     *
     * Time Complexity:  O(1)
     * Space Complexity: O(1)
     */
    public List<Integer> getNeighbors(int vertex) {
        validateVertex(vertex);
        return Collections.unmodifiableList(adjList.get(vertex));
    }

    /**
     * Returns the total number of vertices in the graph.
     *
     * @return the vertex count
     *
     * Time Complexity: O(1)
     */
    public int getVertices() {
        return vertices;
    }

    // -------------------------------------------------------------------------
    // Display
    // -------------------------------------------------------------------------

    /**
     * Prints the adjacency list representation of the graph to standard output.
     *
     * <p>Each line shows a vertex followed by an arrow and its list of neighbors.
     * Example output for a 4-vertex graph with edges (0,1), (0,2), (1,3):
     * <pre>
     * Graph Adjacency List:
     * 0 -> [1, 2]
     * 1 -> [0, 3]
     * 2 -> [0]
     * 3 -> [1]
     * </pre>
     *
     * Time Complexity:  O(V + E)
     * Space Complexity: O(1) auxiliary
     */
    public void display() {
        System.out.println("Graph Adjacency List:");
        for (int i = 0; i < vertices; i++) {
            System.out.println(i + " -> " + adjList.get(i));
        }
    }

    // -------------------------------------------------------------------------
    // Internal helpers
    // -------------------------------------------------------------------------

    /**
     * Validates that the given vertex index is within the valid range
     * {@code [0, vertices-1]}.
     *
     * @param vertex the vertex index to validate
     * @throws IllegalArgumentException if the index is out of range
     */
    private void validateVertex(int vertex) {
        if (vertex < 0 || vertex >= vertices) {
            throw new IllegalArgumentException(
                    "Vertex " + vertex + " is out of range [0, " + (vertices - 1) + "]");
        }
    }
}
