package com.dsa.datastructures;

import com.dsa.datastructures.linear.Stack;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.BeforeEach;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for Stack data structure.
 * Tests verify LIFO behavior and all stack operations.
 */
public class StackTest {
    private Stack<Integer> stack;
    
    @BeforeEach
    public void setUp() {
        stack = new Stack<>();
    }
    
    @Test
    public void testNewStackIsEmpty() {
        assertTrue(stack.isEmpty());
        assertEquals(0, stack.size());
    }
    
    @Test
    public void testPushAddsElement() {
        stack.push(10);
        assertFalse(stack.isEmpty());
        assertEquals(1, stack.size());
    }
    
    @Test
    public void testPushPopSymmetry() {
        stack.push(42);
        assertEquals(42, stack.pop());
        assertTrue(stack.isEmpty());
    }
    
    @Test
    public void testLIFOOrdering() {
        stack.push(1);
        stack.push(2);
        stack.push(3);
        
        assertEquals(3, stack.pop());
        assertEquals(2, stack.pop());
        assertEquals(1, stack.pop());
    }
    
    @Test
    public void testPeekDoesNotRemove() {
        stack.push(100);
        assertEquals(100, stack.peek());
        assertEquals(100, stack.peek());
        assertEquals(1, stack.size());
    }
    
    @Test
    public void testPopOnEmptyStackThrows() {
        assertThrows(IllegalStateException.class, () -> stack.pop());
    }
    
    @Test
    public void testPeekOnEmptyStackThrows() {
        assertThrows(IllegalStateException.class, () -> stack.peek());
    }
    
    @Test
    public void testMultiplePushPop() {
        for (int i = 0; i < 100; i++) {
            stack.push(i);
        }
        assertEquals(100, stack.size());
        
        for (int i = 99; i >= 0; i--) {
            assertEquals(i, stack.pop());
        }
        assertTrue(stack.isEmpty());
    }
    
    @Test
    public void testSizeTracking() {
        assertEquals(0, stack.size());
        stack.push(1);
        assertEquals(1, stack.size());
        stack.push(2);
        assertEquals(2, stack.size());
        stack.pop();
        assertEquals(1, stack.size());
        stack.pop();
        assertEquals(0, stack.size());
    }

    // --- Edge cases ---

    @Test
    public void testReuseAfterEmpty() {
        // Push, drain, then push again — stack should work correctly
        stack.push(5);
        stack.pop();
        assertTrue(stack.isEmpty());
        stack.push(99);
        assertFalse(stack.isEmpty());
        assertEquals(99, stack.peek());
        assertEquals(1, stack.size());
    }

    @Test
    public void testPushNullValue() {
        Stack<String> strStack = new Stack<>();
        strStack.push(null);
        assertEquals(1, strStack.size());
        assertNull(strStack.peek());
        assertNull(strStack.pop());
        assertTrue(strStack.isEmpty());
    }
}
