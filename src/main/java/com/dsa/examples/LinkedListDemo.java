package com.dsa.examples;

import com.dsa.datastructures.linear.SinglyLinkedList;

/**
 * Demonstration of the SinglyLinkedList data structure.
 *
 * This class walks through each operation with printed output so you can
 * follow along and understand what's happening at every step.
 *
 * Run this class to see the LinkedList in action:
 *   java -cp bin com.dsa.examples.LinkedListDemo
 */
public class LinkedListDemo {

    public static void main(String[] args) {
        System.out.println("=== Singly Linked List Demo ===");
        System.out.println("A Singly Linked List is a chain of nodes where each node");
        System.out.println("holds data and a pointer to the next node in the sequence.\n");

        SinglyLinkedList<Integer> list = new SinglyLinkedList<>();

        // --- isEmpty on a fresh list ---
        System.out.println("-- isEmpty --");
        System.out.println("New list created. Is it empty? " + list.isEmpty()); // true
        System.out.println("Size: " + list.size());                              // 0
        System.out.println();

        // --- addFirst: insert at the head in O(1) ---
        System.out.println("-- addFirst (O(1)) --");
        System.out.println("addFirst(30)  — 30 becomes the head");
        list.addFirst(30);
        list.display(); // [30 -> null]

        System.out.println("addFirst(20)  — 20 is inserted before 30");
        list.addFirst(20);
        list.display(); // [20 -> 30 -> null]

        System.out.println("addFirst(10)  — 10 is inserted before 20");
        list.addFirst(10);
        list.display(); // [10 -> 20 -> 30 -> null]
        System.out.println("Size: " + list.size()); // 3
        System.out.println();

        // --- addLast: append to the tail in O(n) ---
        System.out.println("-- addLast (O(n)) --");
        System.out.println("addLast(40)  — 40 is appended after 30 (requires traversal to the tail)");
        list.addLast(40);
        list.display(); // [10 -> 20 -> 30 -> 40 -> null]

        System.out.println("addLast(50)");
        list.addLast(50);
        list.display(); // [10 -> 20 -> 30 -> 40 -> 50 -> null]
        System.out.println("Size: " + list.size()); // 5
        System.out.println();

        // --- contains: linear search in O(n) ---
        System.out.println("-- contains (O(n)) --");
        System.out.println("contains(30)? " + list.contains(30)); // true
        System.out.println("contains(99)? " + list.contains(99)); // false
        System.out.println();

        // --- remove: unlink a node in O(n) ---
        System.out.println("-- remove (O(n)) --");

        System.out.println("remove(10)  — removing the head node");
        list.remove(10);
        list.display(); // [20 -> 30 -> 40 -> 50 -> null]

        System.out.println("remove(30)  — removing a middle node");
        list.remove(30);
        list.display(); // [20 -> 40 -> 50 -> null]

        System.out.println("remove(50)  — removing the tail node");
        list.remove(50);
        list.display(); // [20 -> 40 -> null]

        System.out.println("remove(99)  — element not in list (no-op)");
        list.remove(99);
        list.display(); // [20 -> 40 -> null]
        System.out.println("Size: " + list.size()); // 2
        System.out.println();

        // --- removing until empty ---
        System.out.println("-- Removing all elements --");
        list.remove(20);
        list.remove(40);
        System.out.println("Is list empty now? " + list.isEmpty()); // true
        list.display(); // [empty list]
        System.out.println();

        // --- practical example: browser history (back-stack style) ---
        System.out.println("-- Practical Example: Recent Pages (most recent first) --");
        System.out.println("Each new page visited is added to the front of the list.");
        SinglyLinkedList<String> history = new SinglyLinkedList<>();

        history.addFirst("google.com");
        history.addFirst("github.com");
        history.addFirst("stackoverflow.com");

        System.out.print("Browsing history (most recent first): ");
        history.display();

        System.out.println("Visited stackoverflow.com? " + history.contains("stackoverflow.com")); // true
        System.out.println("Visited amazon.com?         " + history.contains("amazon.com"));       // false

        System.out.println("Removing github.com from history...");
        history.remove("github.com");
        System.out.print("Updated history: ");
        history.display();
        System.out.println();

        System.out.println("=== End of Linked List Demo ===");
    }
}
