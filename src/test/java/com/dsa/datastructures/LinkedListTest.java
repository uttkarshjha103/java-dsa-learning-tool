package com.dsa.datastructures;

import com.dsa.datastructures.linear.SinglyLinkedList;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.BeforeEach;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for SinglyLinkedList data structure.
 * Tests verify all operations and important edge cases.
 */
public class LinkedListTest {

    private SinglyLinkedList<Integer> list;

    @BeforeEach
    public void setUp() {
        list = new SinglyLinkedList<>();
    }

    // --- isEmpty / size ---

    @Test
    public void testNewListIsEmpty() {
        assertTrue(list.isEmpty());
        assertEquals(0, list.size());
    }

    // --- addFirst ---

    @Test
    public void testAddFirstOnEmptyList() {
        list.addFirst(10);
        assertFalse(list.isEmpty());
        assertEquals(1, list.size());
        assertTrue(list.contains(10));
    }

    @Test
    public void testAddFirstPrependsToHead() {
        list.addFirst(1);
        list.addFirst(2);
        list.addFirst(3);
        // List should be: 3 -> 2 -> 1
        assertEquals(3, list.size());
        assertTrue(list.contains(3));
        assertTrue(list.contains(2));
        assertTrue(list.contains(1));
    }

    // --- addLast ---

    @Test
    public void testAddLastOnEmptyList() {
        list.addLast(99);
        assertFalse(list.isEmpty());
        assertEquals(1, list.size());
        assertTrue(list.contains(99));
    }

    @Test
    public void testAddLastAppendsToTail() {
        list.addLast(1);
        list.addLast(2);
        list.addLast(3);
        assertEquals(3, list.size());
        assertTrue(list.contains(1));
        assertTrue(list.contains(2));
        assertTrue(list.contains(3));
    }

    @Test
    public void testAddFirstAndAddLastTogether() {
        list.addLast(2);
        list.addFirst(1);
        list.addLast(3);
        // List should be: 1 -> 2 -> 3
        assertEquals(3, list.size());
    }

    // --- remove ---

    @Test
    public void testRemoveOnEmptyListDoesNothing() {
        // Should not throw
        assertDoesNotThrow(() -> list.remove(5));
        assertTrue(list.isEmpty());
    }

    @Test
    public void testRemoveHeadElement() {
        list.addFirst(10);
        list.addFirst(20);
        // List: 20 -> 10
        list.remove(20);
        assertEquals(1, list.size());
        assertFalse(list.contains(20));
        assertTrue(list.contains(10));
    }

    @Test
    public void testRemoveTailElement() {
        list.addLast(1);
        list.addLast(2);
        list.addLast(3);
        list.remove(3);
        assertEquals(2, list.size());
        assertFalse(list.contains(3));
    }

    @Test
    public void testRemoveMiddleElement() {
        list.addLast(1);
        list.addLast(2);
        list.addLast(3);
        list.remove(2);
        assertEquals(2, list.size());
        assertFalse(list.contains(2));
        assertTrue(list.contains(1));
        assertTrue(list.contains(3));
    }

    @Test
    public void testRemoveOnlyElement() {
        list.addFirst(42);
        list.remove(42);
        assertTrue(list.isEmpty());
        assertEquals(0, list.size());
    }

    @Test
    public void testRemoveNonExistentElementDoesNothing() {
        list.addLast(1);
        list.addLast(2);
        list.remove(99);
        assertEquals(2, list.size());
    }

    @Test
    public void testRemoveFirstOccurrenceOnly() {
        // SinglyLinkedList removes only the first match
        list.addLast(5);
        list.addLast(5);
        list.addLast(5);
        list.remove(5);
        assertEquals(2, list.size());
        assertTrue(list.contains(5)); // duplicates still present
    }

    // --- contains ---

    @Test
    public void testContainsOnEmptyList() {
        assertFalse(list.contains(1));
    }

    @Test
    public void testContainsExistingElement() {
        list.addLast(7);
        assertTrue(list.contains(7));
    }

    @Test
    public void testContainsAbsentElement() {
        list.addLast(7);
        assertFalse(list.contains(99));
    }

    @Test
    public void testContainsAfterRemove() {
        list.addLast(10);
        list.addLast(20);
        list.remove(10);
        assertFalse(list.contains(10));
        assertTrue(list.contains(20));
    }

    // --- size tracking ---

    @Test
    public void testSizeTracking() {
        assertEquals(0, list.size());
        list.addFirst(1);
        assertEquals(1, list.size());
        list.addLast(2);
        assertEquals(2, list.size());
        list.remove(1);
        assertEquals(1, list.size());
        list.remove(2);
        assertEquals(0, list.size());
        assertTrue(list.isEmpty());
    }

    // --- display (smoke test — just verify it doesn't throw) ---

    @Test
    public void testDisplayEmptyList() {
        assertDoesNotThrow(() -> list.display());
    }

    @Test
    public void testDisplayNonEmptyList() {
        list.addLast(1);
        list.addLast(2);
        list.addLast(3);
        assertDoesNotThrow(() -> list.display());
    }

    // --- string type ---

    @Test
    public void testWithStringType() {
        SinglyLinkedList<String> strList = new SinglyLinkedList<>();
        strList.addFirst("hello");
        strList.addLast("world");
        assertTrue(strList.contains("hello"));
        assertTrue(strList.contains("world"));
        strList.remove("hello");
        assertFalse(strList.contains("hello"));
        assertEquals(1, strList.size());
    }
}
