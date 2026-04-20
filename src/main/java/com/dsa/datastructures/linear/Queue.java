package com.dsa.datastructures.linear;

/**
 * Implementation of a Queue data structure using linked nodes.
 *
 * A Queue follows First-In-First-Out (FIFO) principle where elements
 * are added at the rear and removed from the front.
 *
 * Time Complexities:
 * - enqueue: O(1)
 * - dequeue: O(1)
 * - peek:    O(1)
 * - isEmpty: O(1)
 * - size:    O(1)
 *
 * @param <T> the type of elements in the queue
 */
public class Queue<T> {
    private Node<T> front;
    private Node<T> rear;
    private int size;

    /**
     * Inner class representing a node in the queue.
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
     * Constructs an empty queue.
     */
    public Queue() {
        this.front = null;
        this.rear = null;
        this.size = 0;
    }

    /**
     * Adds an element to the rear of the queue.
     *
     * @param data the element to add
     *
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public void enqueue(T data) {
        Node<T> newNode = new Node<>(data);
        if (isEmpty()) {
            front = newNode;
        } else {
            rear.next = newNode;
        }
        rear = newNode;
        size++;
    }

    /**
     * Removes and returns the front element of the queue.
     *
     * @return the front element
     * @throws IllegalStateException if the queue is empty
     *
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public T dequeue() {
        if (isEmpty()) {
            throw new IllegalStateException("Queue is empty");
        }
        T data = front.data;
        front = front.next;
        if (front == null) {
            rear = null;
        }
        size--;
        return data;
    }

    /**
     * Returns the front element without removing it.
     *
     * @return the front element
     * @throws IllegalStateException if the queue is empty
     *
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public T peek() {
        if (isEmpty()) {
            throw new IllegalStateException("Queue is empty");
        }
        return front.data;
    }

    /**
     * Checks if the queue is empty.
     *
     * @return true if the queue contains no elements, false otherwise
     *
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public boolean isEmpty() {
        return front == null;
    }

    /**
     * Returns the number of elements in the queue.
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
