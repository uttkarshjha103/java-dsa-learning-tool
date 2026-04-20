package com.dsa.datastructures;

import com.dsa.datastructures.graph.Graph;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for the Graph data structure.
 *
 * Covers: construction, addEdge, removeEdge, getNeighbors, display,
 * and edge cases such as invalid vertex indices and duplicate edges.
 */
public class GraphTest {

    private Graph graph;

    @BeforeEach
    public void setUp() {
        // A fresh 5-vertex graph (vertices 0-4) before each test
        graph = new Graph(5);
    }

    // -------------------------------------------------------------------------
    // Constructor
    // -------------------------------------------------------------------------

    @Test
    public void testConstructorCreatesCorrectVertexCount() {
        assertEquals(5, graph.getVertices());
    }

    @Test
    public void testConstructorCreatesNoEdges() {
        for (int i = 0; i < 5; i++) {
            assertTrue(graph.getNeighbors(i).isEmpty(),
                    "Vertex " + i + " should have no neighbors initially");
        }
    }

    @Test
    public void testConstructorWithSingleVertex() {
        Graph single = new Graph(1);
        assertEquals(1, single.getVertices());
        assertTrue(single.getNeighbors(0).isEmpty());
    }

    @Test
    public void testConstructorWithZeroVerticesThrows() {
        assertThrows(IllegalArgumentException.class, () -> new Graph(0));
    }

    @Test
    public void testConstructorWithNegativeVerticesThrows() {
        assertThrows(IllegalArgumentException.class, () -> new Graph(-3));
    }

    // -------------------------------------------------------------------------
    // addEdge
    // -------------------------------------------------------------------------

    @Test
    public void testAddEdgeCreatesUndirectedConnection() {
        graph.addEdge(0, 1);
        // Both directions must exist for an undirected graph
        assertTrue(graph.getNeighbors(0).contains(1));
        assertTrue(graph.getNeighbors(1).contains(0));
    }

    @Test
    public void testAddEdgeDoesNotAffectOtherVertices() {
        graph.addEdge(0, 1);
        assertTrue(graph.getNeighbors(2).isEmpty());
        assertTrue(graph.getNeighbors(3).isEmpty());
        assertTrue(graph.getNeighbors(4).isEmpty());
    }

    @Test
    public void testAddMultipleEdgesFromSameVertex() {
        graph.addEdge(0, 1);
        graph.addEdge(0, 2);
        graph.addEdge(0, 3);
        List<Integer> neighbors = graph.getNeighbors(0);
        assertEquals(3, neighbors.size());
        assertTrue(neighbors.contains(1));
        assertTrue(neighbors.contains(2));
        assertTrue(neighbors.contains(3));
    }

    @Test
    public void testAddDuplicateEdgeIsIgnored() {
        graph.addEdge(0, 1);
        graph.addEdge(0, 1); // duplicate
        // Should still have exactly one entry in each direction
        assertEquals(1, graph.getNeighbors(0).size());
        assertEquals(1, graph.getNeighbors(1).size());
    }

    @Test
    public void testAddEdgeWithInvalidSrcThrows() {
        assertThrows(IllegalArgumentException.class, () -> graph.addEdge(-1, 1));
        assertThrows(IllegalArgumentException.class, () -> graph.addEdge(5, 1));
    }

    @Test
    public void testAddEdgeWithInvalidDestThrows() {
        assertThrows(IllegalArgumentException.class, () -> graph.addEdge(0, -1));
        assertThrows(IllegalArgumentException.class, () -> graph.addEdge(0, 5));
    }

    // -------------------------------------------------------------------------
    // removeEdge
    // -------------------------------------------------------------------------

    @Test
    public void testRemoveEdgeDeletesBothDirections() {
        graph.addEdge(1, 2);
        graph.removeEdge(1, 2);
        assertFalse(graph.getNeighbors(1).contains(2));
        assertFalse(graph.getNeighbors(2).contains(1));
    }

    @Test
    public void testRemoveNonExistentEdgeDoesNotThrow() {
        assertDoesNotThrow(() -> graph.removeEdge(0, 4));
    }

    @Test
    public void testRemoveEdgeLeavesOtherEdgesIntact() {
        graph.addEdge(0, 1);
        graph.addEdge(0, 2);
        graph.removeEdge(0, 1);
        assertFalse(graph.getNeighbors(0).contains(1));
        assertTrue(graph.getNeighbors(0).contains(2));  // untouched
    }

    @Test
    public void testRemoveEdgeWithInvalidVertexThrows() {
        assertThrows(IllegalArgumentException.class, () -> graph.removeEdge(-1, 0));
        assertThrows(IllegalArgumentException.class, () -> graph.removeEdge(0, 10));
    }

    @Test
    public void testAddThenRemoveThenAddEdgeAgain() {
        graph.addEdge(2, 3);
        graph.removeEdge(2, 3);
        graph.addEdge(2, 3);
        assertTrue(graph.getNeighbors(2).contains(3));
        assertTrue(graph.getNeighbors(3).contains(2));
    }

    // -------------------------------------------------------------------------
    // getNeighbors
    // -------------------------------------------------------------------------

    @Test
    public void testGetNeighborsReturnsCorrectList() {
        graph.addEdge(0, 1);
        graph.addEdge(0, 3);
        List<Integer> neighbors = graph.getNeighbors(0);
        assertEquals(2, neighbors.size());
        assertTrue(neighbors.contains(1));
        assertTrue(neighbors.contains(3));
    }

    @Test
    public void testGetNeighborsReturnsList() {
        // getNeighbors must return a List (required by BFS/DFS/Dijkstra tasks)
        graph.addEdge(0, 1);
        assertInstanceOf(List.class, graph.getNeighbors(0));
    }

    @Test
    public void testGetNeighborsWithInvalidVertexThrows() {
        assertThrows(IllegalArgumentException.class, () -> graph.getNeighbors(-1));
        assertThrows(IllegalArgumentException.class, () -> graph.getNeighbors(5));
    }

    @Test
    public void testGetNeighborsReturnedListIsUnmodifiable() {
        graph.addEdge(0, 1);
        List<Integer> neighbors = graph.getNeighbors(0);
        assertThrows(UnsupportedOperationException.class, () -> neighbors.add(99));
    }

    // -------------------------------------------------------------------------
    // display (smoke test — verify no exceptions)
    // -------------------------------------------------------------------------

    @Test
    public void testDisplayOnEmptyGraph() {
        assertDoesNotThrow(() -> graph.display());
    }

    @Test
    public void testDisplayWithEdges() {
        graph.addEdge(0, 1);
        graph.addEdge(1, 2);
        graph.addEdge(2, 3);
        assertDoesNotThrow(() -> graph.display());
    }

    // -------------------------------------------------------------------------
    // Larger graph scenario
    // -------------------------------------------------------------------------

    @Test
    public void testCompleteGraphAllNeighborsPresent() {
        // Build K4 (complete graph on 4 vertices)
        Graph k4 = new Graph(4);
        for (int i = 0; i < 4; i++) {
            for (int j = i + 1; j < 4; j++) {
                k4.addEdge(i, j);
            }
        }
        // Every vertex should have exactly 3 neighbors
        for (int i = 0; i < 4; i++) {
            assertEquals(3, k4.getNeighbors(i).size(),
                    "Vertex " + i + " should have 3 neighbors in K4");
        }
    }
}
