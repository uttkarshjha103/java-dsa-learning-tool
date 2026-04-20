package com.dsa.algorithms;

import com.dsa.algorithms.graph.BFS;
import com.dsa.algorithms.graph.DFS;
import com.dsa.algorithms.graph.Dijkstra;
import com.dsa.datastructures.graph.Graph;
import com.dsa.datastructures.graph.WeightedGraph;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for BFS, DFS, and Dijkstra graph algorithms.
 *
 * <p>Validates Requirements AC 6.1 (BFS), AC 6.2 (DFS), AC 6.3 (Dijkstra).
 */
public class GraphAlgorithmTest {

    // =========================================================================
    // BFS Tests
    // =========================================================================

    @Test
    void bfs_connectedGraph_visitsAllVertices() {
        // 0 - 1 - 2
        //     |
        //     3
        Graph g = new Graph(4);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(1, 3);

        List<Integer> order = BFS.traverseToList(g, 0);

        assertEquals(4, order.size(), "All 4 vertices should be visited");
        assertTrue(order.containsAll(List.of(0, 1, 2, 3)));
    }

    @Test
    void bfs_startVertex_isFirstInOrder() {
        Graph g = new Graph(3);
        g.addEdge(0, 1);
        g.addEdge(1, 2);

        List<Integer> order = BFS.traverseToList(g, 0);
        assertEquals(0, order.get(0), "Start vertex should be first");
    }

    @Test
    void bfs_levelOrder_neighborsBeforeDeepNodes() {
        // 0 - 1 - 3
        // |
        // 2
        Graph g = new Graph(4);
        g.addEdge(0, 1);
        g.addEdge(0, 2);
        g.addEdge(1, 3);

        List<Integer> order = BFS.traverseToList(g, 0);

        // 0 must come before 1 and 2; 1 and 2 must come before 3
        assertTrue(order.indexOf(0) < order.indexOf(1));
        assertTrue(order.indexOf(0) < order.indexOf(2));
        assertTrue(order.indexOf(1) < order.indexOf(3));
    }

    @Test
    void bfs_disconnectedGraph_onlyVisitsReachableVertices() {
        // Component 1: 0-1-2   Component 2: 3-4
        Graph g = new Graph(5);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(3, 4);

        List<Integer> order = BFS.traverseToList(g, 0);

        assertEquals(3, order.size(), "Only 3 reachable vertices from 0");
        assertTrue(order.containsAll(List.of(0, 1, 2)));
        assertFalse(order.contains(3));
        assertFalse(order.contains(4));
    }

    @Test
    void bfs_singleNode_returnsJustThatNode() {
        Graph g = new Graph(1);
        List<Integer> order = BFS.traverseToList(g, 0);
        assertEquals(List.of(0), order);
    }

    @Test
    void bfs_linearChain_visitsInOrder() {
        // 0 - 1 - 2 - 3 - 4
        Graph g = new Graph(5);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(2, 3);
        g.addEdge(3, 4);

        List<Integer> order = BFS.traverseToList(g, 0);
        assertEquals(List.of(0, 1, 2, 3, 4), order);
    }

    @Test
    void bfs_cycleGraph_noInfiniteLoop() {
        // 0 - 1 - 2 - 0 (triangle)
        Graph g = new Graph(3);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(2, 0);

        List<Integer> order = BFS.traverseToList(g, 0);
        assertEquals(3, order.size(), "Each vertex visited exactly once");
    }

    // =========================================================================
    // DFS Tests
    // =========================================================================

    @Test
    void dfs_connectedGraph_visitsAllVertices() {
        Graph g = new Graph(4);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(1, 3);

        List<Integer> order = DFS.traverseToList(g, 0);

        assertEquals(4, order.size(), "All 4 vertices should be visited");
        assertTrue(order.containsAll(List.of(0, 1, 2, 3)));
    }

    @Test
    void dfs_startVertex_isFirstInOrder() {
        Graph g = new Graph(3);
        g.addEdge(0, 1);
        g.addEdge(1, 2);

        List<Integer> order = DFS.traverseToList(g, 0);
        assertEquals(0, order.get(0), "Start vertex should be first");
    }

    @Test
    void dfs_disconnectedGraph_onlyVisitsReachableVertices() {
        // Component 1: 0-1-2   Component 2: 3-4
        Graph g = new Graph(5);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(3, 4);

        List<Integer> order = DFS.traverseToList(g, 0);

        assertEquals(3, order.size(), "Only 3 reachable vertices from 0");
        assertTrue(order.containsAll(List.of(0, 1, 2)));
        assertFalse(order.contains(3));
        assertFalse(order.contains(4));
    }

    @Test
    void dfs_singleNode_returnsJustThatNode() {
        Graph g = new Graph(1);
        List<Integer> order = DFS.traverseToList(g, 0);
        assertEquals(List.of(0), order);
    }

    @Test
    void dfs_cycleGraph_noInfiniteLoop() {
        // 0 - 1 - 2 - 0 (triangle)
        Graph g = new Graph(3);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(2, 0);

        List<Integer> order = DFS.traverseToList(g, 0);
        assertEquals(3, order.size(), "Each vertex visited exactly once");
    }

    @Test
    void dfs_linearChain_visitsInDepthOrder() {
        // 0 - 1 - 2 - 3 - 4
        Graph g = new Graph(5);
        g.addEdge(0, 1);
        g.addEdge(1, 2);
        g.addEdge(2, 3);
        g.addEdge(3, 4);

        List<Integer> order = DFS.traverseToList(g, 0);
        assertEquals(List.of(0, 1, 2, 3, 4), order);
    }

    // =========================================================================
    // BFS vs DFS comparison
    // =========================================================================

    @Test
    void bfsAndDfs_sameGraph_visitSameVertices() {
        Graph g = new Graph(6);
        g.addEdge(0, 1);
        g.addEdge(0, 2);
        g.addEdge(1, 3);
        g.addEdge(1, 4);
        g.addEdge(2, 5);

        List<Integer> bfsOrder = BFS.traverseToList(g, 0);
        List<Integer> dfsOrder = DFS.traverseToList(g, 0);

        // Both must visit all 6 vertices
        assertEquals(6, bfsOrder.size());
        assertEquals(6, dfsOrder.size());
        assertTrue(bfsOrder.containsAll(List.of(0, 1, 2, 3, 4, 5)));
        assertTrue(dfsOrder.containsAll(List.of(0, 1, 2, 3, 4, 5)));
    }

    // =========================================================================
    // Dijkstra Tests
    // =========================================================================

    @Test
    void dijkstra_simpleGraph_correctDistances() {
        // 0 --4-- 1 --2-- 2
        //  \             /
        //   ----7-------
        WeightedGraph g = new WeightedGraph(3);
        g.addEdge(0, 1, 4);
        g.addEdge(1, 2, 2);
        g.addEdge(0, 2, 7);

        int[] dist = Dijkstra.shortestPath(g, 0);

        assertEquals(0, dist[0], "Distance to self is 0");
        assertEquals(4, dist[1], "Shortest path 0→1 = 4");
        assertEquals(6, dist[2], "Shortest path 0→1→2 = 4+2=6, not direct 7");
    }

    @Test
    void dijkstra_startVertex_distanceIsZero() {
        WeightedGraph g = new WeightedGraph(3);
        g.addEdge(0, 1, 5);
        g.addEdge(1, 2, 3);

        int[] dist = Dijkstra.shortestPath(g, 1);
        assertEquals(0, dist[1], "Distance from start to itself is always 0");
    }

    @Test
    void dijkstra_linearChain_correctCumulativeDistances() {
        // 0 --1-- 1 --2-- 2 --3-- 3
        WeightedGraph g = new WeightedGraph(4);
        g.addEdge(0, 1, 1);
        g.addEdge(1, 2, 2);
        g.addEdge(2, 3, 3);

        int[] dist = Dijkstra.shortestPath(g, 0);

        assertEquals(0, dist[0]);
        assertEquals(1, dist[1]);
        assertEquals(3, dist[2]);
        assertEquals(6, dist[3]);
    }

    @Test
    void dijkstra_disconnectedGraph_unreachableIsInfinity() {
        // Component 1: 0-1   Component 2: 2-3
        WeightedGraph g = new WeightedGraph(4);
        g.addEdge(0, 1, 5);
        g.addEdge(2, 3, 3);

        int[] dist = Dijkstra.shortestPath(g, 0);

        assertEquals(0, dist[0]);
        assertEquals(5, dist[1]);
        assertEquals(Dijkstra.INFINITY, dist[2], "Vertex 2 is unreachable");
        assertEquals(Dijkstra.INFINITY, dist[3], "Vertex 3 is unreachable");
    }

    @Test
    void dijkstra_singleNode_distanceIsZero() {
        WeightedGraph g = new WeightedGraph(1);
        int[] dist = Dijkstra.shortestPath(g, 0);
        assertEquals(0, dist[0]);
    }

    @Test
    void dijkstra_multiplePathsToSameVertex_choosesMinimum() {
        // Classic diamond: 0→1 (1), 0→2 (4), 1→3 (2), 2→3 (1)
        // Shortest 0→3: via 0→1→3 = 3, not 0→2→3 = 5
        WeightedGraph g = new WeightedGraph(4);
        g.addEdge(0, 1, 1);
        g.addEdge(0, 2, 4);
        g.addEdge(1, 3, 2);
        g.addEdge(2, 3, 1);

        int[] dist = Dijkstra.shortestPath(g, 0);

        assertEquals(0, dist[0]);
        assertEquals(1, dist[1]);
        assertEquals(4, dist[2]);
        assertEquals(3, dist[3], "Shortest path 0→1→3 = 1+2=3");
    }

    @Test
    void dijkstra_allEdgesSameWeight_equivalentToBFS() {
        // When all weights are 1, Dijkstra distances equal BFS hop counts
        WeightedGraph g = new WeightedGraph(4);
        g.addEdge(0, 1, 1);
        g.addEdge(0, 2, 1);
        g.addEdge(1, 3, 1);

        int[] dist = Dijkstra.shortestPath(g, 0);

        assertEquals(0, dist[0]);
        assertEquals(1, dist[1]);
        assertEquals(1, dist[2]);
        assertEquals(2, dist[3]);
    }

    // =========================================================================
    // Additional edge cases
    // =========================================================================

    @Test
    void dijkstra_zeroWeightEdge_handledCorrectly() {
        // Zero-weight edges are valid for Dijkstra (non-negative weights)
        WeightedGraph g = new WeightedGraph(3);
        g.addEdge(0, 1, 0);
        g.addEdge(1, 2, 5);

        int[] dist = Dijkstra.shortestPath(g, 0);

        assertEquals(0, dist[0]);
        assertEquals(0, dist[1], "Zero-weight edge: dist to 1 should be 0");
        assertEquals(5, dist[2], "dist to 2 via zero-weight edge: 0+5=5");
    }

    @Test
    void bfs_largerConnectedGraph_visitsAllVertices() {
        // 7-vertex graph — ensures BFS scales beyond trivial cases
        Graph g = new Graph(7);
        g.addEdge(0, 1); g.addEdge(0, 2);
        g.addEdge(1, 3); g.addEdge(1, 4);
        g.addEdge(2, 5); g.addEdge(2, 6);

        List<Integer> order = BFS.traverseToList(g, 0);
        assertEquals(7, order.size());
        assertTrue(order.containsAll(List.of(0, 1, 2, 3, 4, 5, 6)));
        assertEquals(0, order.get(0));
    }

    @Test
    void dfs_largerConnectedGraph_visitsAllVertices() {
        Graph g = new Graph(7);
        g.addEdge(0, 1); g.addEdge(0, 2);
        g.addEdge(1, 3); g.addEdge(1, 4);
        g.addEdge(2, 5); g.addEdge(2, 6);

        List<Integer> order = DFS.traverseToList(g, 0);
        assertEquals(7, order.size());
        assertTrue(order.containsAll(List.of(0, 1, 2, 3, 4, 5, 6)));
        assertEquals(0, order.get(0));
    }
}
