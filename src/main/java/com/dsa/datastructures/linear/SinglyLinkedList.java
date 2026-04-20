package com.dsa.datastructures.linear;

/**
 * Implementation of a Singly Linked List data structure using linked nodes.
 *
 * A Singly Linked List is a linear data structure where each element (node)
 * contains data and a reference to the next node in the sequence. Unlike
 * arrays, linked lists do not require contiguous memory and support efficient
 * insertion at the head.
 *
 * Time Complexities:
 * - addFirst:  O(1)
 * - addLast:   O(n)
 * - remove:    O(n)
 * - contains:  O(n)
 * - display:   O(n)
 * - size:      O(1)
 * - isEmpty:   O(1)
 *
 * @param <T> the type of elements in the linked list
 */
public class SinglyLinkedList<T> {

    private Node<T> head;
    private int size;

    /**
     * Inner class representing a node in the linked list.
     * Each node holds data and a pointer to the next node.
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
     * Constructs an empty singly linked list.
     */
    public SinglyLinkedList() {
        this.head = null;
        this.size = 0;
    }

    /**
     * Inserts a new element at the beginning of the list.
     *
     * The new node becomes the new head, and its next pointer is set
     * to the previous head. This is the most efficient insertion operation
     * since no traversal is needed.
     *
     * @param data the element to add at the front
     *
     * Time Complexity: O(1) — no traversal required
     * Space Complexity: O(1)
     */
    public void addFirst(T data) {
        Node<T> newNode = new Node<>(data);
        newNode.next = head;
        head = newNode;
        size++;
    }

    /**
     * Appends a new element at the end of the list.
     *
     * The list must be traversed to find the last node before the new
     * node can be linked. If the list is empty, the new node becomes
     * the head.
     *
     * @param data the element to add at the end
     *
     * Time Complexity: O(n) — must traverse to the tail
     * Space Complexity: O(1)
     */
    public void addLast(T data) {
        Node<T> newNode = new Node<>(data);
        if (isEmpty()) {
            head = newNode;
        } else {
            Node<T> current = head;
            // Walk to the last node
            while (current.next != null) {
                current = current.next;
            }
            current.next = newNode;
        }
        size++;
    }

    /**
     * Removes the first occurrence of the specified element from the list.
     *
     * The list is traversed to find the node containing the target data.
     * The predecessor node's next pointer is updated to skip over the
     * removed node. If the element is not found, the list is unchanged.
     *
     * @param data the element to remove
     *
     * Time Complexity: O(n) — must traverse to find the element
     * Space Complexity: O(1)
     */
    public void remove(T data) {
        if (isEmpty()) {
            return;
        }

        // Special case: removing the head node
        if (head.data.equals(data)) {
            head = head.next;
            size--;
            return;
        }

        // Traverse to find the node just before the target
        Node<T> current = head;
        while (current.next != null) {
            if (current.next.data.equals(data)) {
                current.next = current.next.next; // unlink the target node
                size--;
                return;
            }
            current = current.next;
        }
        // Element not found — list is unchanged
    }

    /**
     * Checks whether the list contains the specified element.
     *
     * Traverses the list from head to tail comparing each node's data
     * with the target using {@code equals}.
     *
     * @param data the element to search for
     * @return {@code true} if the element is found, {@code false} otherwise
     *
     * Time Complexity: O(n) — linear scan of all nodes
     * Space Complexity: O(1)
     */
    public boolean contains(T data) {
        Node<T> current = head;
        while (current != null) {
            if (current.data.equals(data)) {
                return true;
            }
            current = current.next;
        }
        return false;
    }

    /**
     * Prints all elements in the list from head to tail.
     *
     * Output format: {@code [a -> b -> c -> null]}
     * If the list is empty, prints {@code [empty list]}.
     *
     * Time Complexity: O(n) — visits every node once
     * Space Complexity: O(1)
     */
    public void display() {
        if (isEmpty()) {
            System.out.println("[empty list]");
            return;
        }

        StringBuilder sb = new StringBuilder("[");
        Node<T> current = head;
        while (current != null) {
            sb.append(current.data);
            if (current.next != null) {
                sb.append(" -> ");
            }
            current = current.next;
        }
        sb.append(" -> null]");
        System.out.println(sb.toString());
    }

    /**
     * Checks if the list contains no elements.
     *
     * @return {@code true} if the list is empty, {@code false} otherwise
     *
     * Time Complexity: O(1)
     * Space Complexity: O(1)
     */
    public boolean isEmpty() {
        return head == null;
    }

    /**
     * Returns the number of elements in the list.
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
