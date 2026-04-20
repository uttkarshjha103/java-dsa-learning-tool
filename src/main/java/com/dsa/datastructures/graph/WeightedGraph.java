package com.dsa.datastructures.graph;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * An undirected weighted graph using an adjacency list representation.
 *
 * <p>Each edge stores both the destination vertex and a non-negative integer
 * weight. This is the graph type required by Dijkstra's shortest-path algorithm.
 *
 * <p>Vertices are identified by integer indices in the range {@code [0, vertices-1]}.
 *
 * <p>Time Complexities:
 * <ul>
 *   <li>addEdge:      O(degree(v)) for duplicate check</li>
 *   <li>getNeighbors: O(1)</li>
 *   <li>display:      O(V + E)</li>
 * </ul>
 *
 * <p>Space Complexity: O(V + E)
 */
public class WeightedGraph {

    /**
     * Represents a directed weighted edge to a destination vertex.
     */
    public static class Edge {
        /** The destination vertex of this edge. */
        public final int dest;
        /** The non-negative weight of this edge. */
        public final int weight;

        /**
         * Constructs a weighted edge.
         *
         * @param dest   destination vertex index
         * @param weight edge weight (must be &ge; 0)
         */
        public Edge(int dest, int weight) {
            this.dest = dest;
            this.weight = weight;
        }

        @Override
        public String toString() {
            return dest + "(w=" + weight + ")";
        }
    }

    /** Total number of vertices. */
    private final int vertices;

    /** Adjacency list: adjList.get(v) holds all weighted edges from vertex v. */
    private final List<List<Edge>> adjList;

    // -------------------------------------------------------------------------
    // Constructor
    // -------------------------------------------------------------------------

    /**
     * Constructs an empty weighted graph with the given number of vertices.
     *
     * @param vertices number of vertices; must be &gt; 0
     * @throws IllegalArgumentException if {@code vertices} &lt; 1
     *
     * Time Complexity:  O(V)
     * Space Complexity: O(V)
     */
    public WeightedGraph(int vertices) {
        if (vertices < 1) {
            throw new IllegalArgumentException(
                    "Number of vertices must be at least 1, got: " + vertices);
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
     * Adds an undirected weighted edge between {@code src} and {@code dest}.
     *
     * <p>Both directions are added (src→dest and dest→src) with the same weight.
     * Duplicate edges (same src/dest pair) are silently ignored.
     *
     * @param src    source vertex index
     * @param dest   destination vertex index
     * @param weight edge weight (should be &ge; 0 for Dijkstra correctness)
     * @throws IllegalArgumentException if either vertex is out of range
     *
     * Time Complexity:  O(degree(src)) for duplicate check
     * Space Complexity: O(1) amortized
     */
    public void addEdge(int src, int dest, int weight) {
        validateVertex(src);
        validateVertex(dest);

        // Avoid duplicate edges
        if (!hasEdge(src, dest)) {
            adjList.get(src).add(new Edge(dest, weight));
            adjList.get(dest).add(new Edge(src, weight));
        }
    }

    // -------------------------------------------------------------------------
    // Query
    // -------------------------------------------------------------------------

    /**
     * Returns an unmodifiable view of the weighted edges from {@code vertex}.
     *
     * @param vertex the vertex whose edges are requested
     * @return unmodifiable list of {@link Edge} objects
     * @throws IllegalArgumentException if the vertex index is out of range
     *
     * Time Complexity:  O(1)
     * Space Complexity: O(1)
     */
    public List<Edge> getNeighbors(int vertex) {
        validateVertex(vertex);
        return Collections.unmodifiableList(adjList.get(vertex));
    }

    /**
     * Returns the total number of vertices in the graph.
     *
     * @return vertex count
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
     * Prints the weighted adjacency list to standard output.
     *
     * <p>Example output for a 3-vertex graph with edges (0,1,4) and (1,2,2):
     * <pre>
     * Weighted Graph Adjacency List:
     * 0 -> [1(w=4)]
     * 1 -> [0(w=4), 2(w=2)]
     * 2 -> [1(w=2)]
     * </pre>
     *
     * Time Complexity:  O(V + E)
     * Space Complexity: O(1) auxiliary
     */
    public void display() {
        System.out.println("Weighted Graph Adjacency List:");
        for (int i = 0; i < vertices; i++) {
            System.out.println(i + " -> " + adjList.get(i));
        }
    }

    // -------------------------------------------------------------------------
    // Internal helpers
    // -------------------------------------------------------------------------

    /**
     * Returns true if an edge from {@code src} to {@code dest} already exists.
     */
    private boolean hasEdge(int src, int dest) {
        for (Edge e : adjList.get(src)) {
            if (e.dest == dest) return true;
        }
        return false;
    }

    /**
     * Validates that the given vertex index is within {@code [0, vertices-1]}.
     *
     * @throws IllegalArgumentException if out of range
     */
    private void validateVertex(int vertex) {
        if (vertex < 0 || vertex >= vertices) {
            throw new IllegalArgumentException(
                    "Vertex " + vertex + " is out of range [0, " + (vertices - 1) + "]");
        }
    }
}
