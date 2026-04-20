package com.dsa.datastructures;

import com.dsa.datastructures.linear.Queue;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.BeforeEach;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for Queue data structure.
 * Tests verify FIFO behavior and all queue operations.
 */
public class QueueTest {
    private Queue<Integer> queue;

    @BeforeEach
    public void setUp() {
        queue = new Queue<>();
    }

    @Test
    public void testNewQueueIsEmpty() {
        assertTrue(queue.isEmpty());
        assertEquals(0, queue.size());
    }

    @Test
    public void testEnqueueAddsElement() {
        queue.enqueue(10);
        assertFalse(queue.isEmpty());
        assertEquals(1, queue.size());
    }

    @Test
    public void testEnqueueDequeueSymmetry() {
        queue.enqueue(42);
        assertEquals(42, queue.dequeue());
        assertTrue(queue.isEmpty());
    }

    @Test
    public void testFIFOOrdering() {
        queue.enqueue(1);
        queue.enqueue(2);
        queue.enqueue(3);

        assertEquals(1, queue.dequeue());
        assertEquals(2, queue.dequeue());
        assertEquals(3, queue.dequeue());
    }

    @Test
    public void testPeekDoesNotRemove() {
        queue.enqueue(100);
        assertEquals(100, queue.peek());
        assertEquals(100, queue.peek());
        assertEquals(1, queue.size());
    }

    @Test
    public void testPeekReturnsFront() {
        queue.enqueue(5);
        queue.enqueue(10);
        assertEquals(5, queue.peek()); // front is 5, not 10
    }

    @Test
    public void testDequeueOnEmptyQueueThrows() {
        assertThrows(IllegalStateException.class, () -> queue.dequeue());
    }

    @Test
    public void testPeekOnEmptyQueueThrows() {
        assertThrows(IllegalStateException.class, () -> queue.peek());
    }

    @Test
    public void testRearBecomesNullAfterLastDequeue() {
        queue.enqueue(1);
        queue.dequeue();
        assertTrue(queue.isEmpty());
        // Enqueue again to verify rear is properly reset
        queue.enqueue(2);
        assertEquals(2, queue.peek());
        assertEquals(1, queue.size());
    }

    @Test
    public void testMultipleEnqueueDequeue() {
        for (int i = 0; i < 100; i++) {
            queue.enqueue(i);
        }
        assertEquals(100, queue.size());

        for (int i = 0; i < 100; i++) {
            assertEquals(i, queue.dequeue());
        }
        assertTrue(queue.isEmpty());
    }

    @Test
    public void testSizeTracking() {
        assertEquals(0, queue.size());
        queue.enqueue(1);
        assertEquals(1, queue.size());
        queue.enqueue(2);
        assertEquals(2, queue.size());
        queue.dequeue();
        assertEquals(1, queue.size());
        queue.dequeue();
        assertEquals(0, queue.size());
    }

    // --- Edge cases ---

    @Test
    public void testInterleavedEnqueueDequeue() {
        // Interleave operations rather than batch — tests pointer integrity
        queue.enqueue(1);
        assertEquals(1, queue.dequeue());
        queue.enqueue(2);
        queue.enqueue(3);
        assertEquals(2, queue.dequeue());
        queue.enqueue(4);
        assertEquals(3, queue.dequeue());
        assertEquals(4, queue.dequeue());
        assertTrue(queue.isEmpty());
    }

    @Test
    public void testReuseAfterEmpty() {
        queue.enqueue(10);
        queue.dequeue();
        assertTrue(queue.isEmpty());
        // Re-use the queue after draining it
        queue.enqueue(20);
        assertEquals(20, queue.peek());
        assertEquals(1, queue.size());
    }
}
