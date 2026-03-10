package com.dsa.datastructures.linear;

/**
 * Implementation of a Stack data structure using linked nodes.
 * 
 * A Stack follows Last-In-First-Out (LIFO) principle where elements
 * are added and removed from the same end (top).
 * 
 * Time Complexities:
 * - push: O(1)
 * - pop: O(1)
 * - peek: O(1)
 * - isEmpty: O(1)
 * - size: O(1)
 * 
 * @param <T> the type of elements in the stack
 */
public class Stack<T> {
    private Node<T> top;
    private int size;
    
    /**
     * Inner class representing a node in the stack.
     * Each node contains data and a reference to the next node.
     * 
     * @param <T> the type of data stored in the node
     */
    private static class Node<T> {
        T data;
        Node<T> next;
        
        /**
         * Constructs a new node with the given data.
         * 
         * @param data the data to store in this node
         */
        Node(T data) {
            this.data = data;
            this.next = null;
        }
    }
    
    /**
     * Constructs an empty stack.
     */
    public Stack() {
        this.top = null;
        this.size = 0;
    }
    
    /**
     * Adds an element to the top of the stack.
     * 
     * @param data the element to push onto the stack
     * 
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public void push(T data) {
        Node<T> newNode = new Node<>(data);
        newNode.next = top;
        top = newNode;
        size++;
    }
    
    /**
     * Removes and returns the top element from the stack.
     * 
     * @return the top element
     * @throws IllegalStateException if the stack is empty
     * 
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public T pop() {
        if (isEmpty()) {
            throw new IllegalStateException("Stack is empty");
        }
        T data = top.data;
        top = top.next;
        size--;
        return data;
    }
    
    /**
     * Returns the top element without removing it.
     * 
     * @return the top element
     * @throws IllegalStateException if the stack is empty
     * 
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public T peek() {
        if (isEmpty()) {
            throw new IllegalStateException("Stack is empty");
        }
        return top.data;
    }
    
    /**
     * Checks if the stack is empty.
     * 
     * @return true if the stack contains no elements, false otherwise
     * 
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public boolean isEmpty() {
        return top == null;
    }
    
    /**
     * Returns the number of elements in the stack.
     * 
     * @return the number of elements
     * 
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public int size() {
        return size;
    }
}
