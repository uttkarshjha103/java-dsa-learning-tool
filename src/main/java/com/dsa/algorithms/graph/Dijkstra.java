package com.dsa.algorithms.graph;

import com.dsa.datastructures.graph.WeightedGraph;
import com.dsa.datastructures.graph.WeightedGraph.Edge;

import java.util.Arrays;
import java.util.PriorityQueue;

/**
 * Dijkstra's shortest-path algorithm for non-negative weighted graphs.
 *
 * <p>Dijkstra's algorithm finds the shortest distance from a single source
 * vertex to every other vertex in a weighted graph. It works by greedily
 * selecting the unvisited vertex with the smallest known distance, then
 * relaxing (updating) the distances to its neighbors.
 *
 * <p><strong>Precondition:</strong> All edge weights must be non-negative.
 * Negative weights will produce incorrect results (use Bellman-Ford instead).
 *
 * <p>This implementation uses a min-heap (priority queue) for efficient
 * extraction of the minimum-distance vertex.
 *
 * <p>Time Complexity:  O((V + E) log V) — each vertex/edge processed once,
 *                      priority queue operations cost O(log V)
 * <p>Space Complexity: O(V) — distance array + priority queue
 *
 * <p>Where V = number of vertices, E = number of edges.
 */
public class Dijkstra {

    /** Sentinel value representing an unreachable vertex. */
    public static final int INFINITY = Integer.MAX_VALUE;

    /**
     * Computes the shortest distance from {@code start} to every other vertex
     * in the weighted graph {@code g}.
     *
     * <p>Algorithm steps:
     * <ol>
     *   <li>Initialise all distances to {@link #INFINITY}, except {@code start} = 0.</li>
     *   <li>Add {@code start} to a min-heap keyed by distance.</li>
     *   <li>While the heap is not empty:
     *     <ol type="a">
     *       <li>Extract the vertex {@code u} with the smallest tentative distance.</li>
     *       <li>Skip {@code u} if we already found a shorter path (stale entry).</li>
     *       <li>For each neighbor {@code v} of {@code u}: if
     *           {@code dist[u] + weight(u,v) < dist[v]}, update {@code dist[v]}
     *           and push {@code v} onto the heap.</li>
     *     </ol>
     *   </li>
     * </ol>
     *
     * <p>Vertices unreachable from {@code start} retain the value
     * {@link #INFINITY} in the returned array.
     *
     * @param g     the weighted graph; must not be null
     * @param start the source vertex index (0-based)
     * @return an array {@code dist} where {@code dist[i]} is the shortest
     *         distance from {@code start} to vertex {@code i}, or
     *         {@link #INFINITY} if unreachable
     * @throws IllegalArgumentException if {@code start} is out of range
     *
     * Time Complexity:  O((V + E) log V)
     * Space Complexity: O(V)
     */
    public static int[] shortestPath(WeightedGraph g, int start) {
        int v = g.getVertices();
        int[] dist = new int[v];

        // Step 1: initialise all distances to infinity
        Arrays.fill(dist, INFINITY);
        dist[start] = 0;

        // Min-heap: int[] {distance, vertex}
        PriorityQueue<int[]> minHeap = new PriorityQueue<>((a, b) -> a[0] - b[0]);
        minHeap.offer(new int[]{0, start});

        while (!minHeap.isEmpty()) {
            int[] entry = minHeap.poll();
            int currentDist = entry[0];
            int u = entry[1];

            // Step 3b: skip stale heap entries
            if (currentDist > dist[u]) {
                continue;
            }

            // Step 3c: relax edges from u
            for (Edge edge : g.getNeighbors(u)) {
                int newDist = dist[u] + edge.weight;
                if (newDist < dist[edge.dest]) {
                    dist[edge.dest] = newDist;
                    minHeap.offer(new int[]{newDist, edge.dest});
                }
            }
        }

        return dist;
    }

    /**
     * Prints the shortest distances from {@code start} to all other vertices.
     *
     * <p>Unreachable vertices are displayed as "∞".
     *
     * @param g     the weighted graph; must not be null
     * @param start the source vertex index (0-based)
     *
     * Time Complexity:  O((V + E) log V)
     * Space Complexity: O(V)
     */
    public static void printShortestPaths(WeightedGraph g, int start) {
        int[] dist = shortestPath(g, start);
        System.out.println("Dijkstra's shortest paths from vertex " + start + ":");
        for (int i = 0; i < dist.length; i++) {
            String distStr = (dist[i] == INFINITY) ? "∞" : String.valueOf(dist[i]);
            System.out.printf("  vertex %d → %s%n", i, distStr);
        }
    }
}
