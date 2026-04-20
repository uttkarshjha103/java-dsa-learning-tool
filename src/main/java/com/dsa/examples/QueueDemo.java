package com.dsa.examples;

import com.dsa.datastructures.linear.Queue;

/**
 * Demonstration of the Queue data structure.
 *
 * This class shows how a Queue works using the FIFO (First-In-First-Out)
 * principle. Each operation is shown with printed output so you can
 * follow along and understand what's happening at each step.
 *
 * Run this class to see the Queue in action:
 *   java -cp bin com.dsa.examples.QueueDemo
 */
public class QueueDemo {

    public static void main(String[] args) {
        System.out.println("=== Queue Demo ===");
        System.out.println("A Queue follows FIFO: First-In, First-Out.");
        System.out.println("Think of a checkout line — the first person in is the first person served.\n");

        Queue<Integer> queue = new Queue<>();

        // --- isEmpty on a fresh queue ---
        System.out.println("-- isEmpty --");
        System.out.println("New queue created. Is it empty? " + queue.isEmpty()); // true
        System.out.println("Size: " + queue.size());                              // 0
        System.out.println();

        // --- enqueue: add elements to the rear ---
        System.out.println("-- enqueue --");
        System.out.println("Enqueueing 10 (joins the back of the line)...");
        queue.enqueue(10);
        System.out.println("  Queue size is now: " + queue.size());   // 1

        System.out.println("Enqueueing 20...");
        queue.enqueue(20);
        System.out.println("  Queue size is now: " + queue.size());   // 2

        System.out.println("Enqueueing 30...");
        queue.enqueue(30);
        System.out.println("  Queue size is now: " + queue.size());   // 3

        System.out.println("Is the queue empty now? " + queue.isEmpty()); // false
        System.out.println();

        // --- peek: look at the front without removing it ---
        System.out.println("-- peek --");
        System.out.println("Peeking at the front element (does NOT remove it): " + queue.peek()); // 10
        System.out.println("Size after peek: " + queue.size()); // still 3
        System.out.println();

        // --- dequeue: remove elements from the front (FIFO order) ---
        System.out.println("-- dequeue --");
        System.out.println("Dequeueing elements one by one (expect 10, 20, 30 — same as enqueue order):");

        int first = queue.dequeue();
        System.out.println("  Dequeued: " + first + "  | Size now: " + queue.size()); // 10, size 2

        int second = queue.dequeue();
        System.out.println("  Dequeued: " + second + "  | Size now: " + queue.size()); // 20, size 1

        int third = queue.dequeue();
        System.out.println("  Dequeued: " + third + "  | Size now: " + queue.size()); // 30, size 0

        System.out.println("Queue empty after all dequeues? " + queue.isEmpty()); // true
        System.out.println();

        // --- error handling: dequeue/peek on empty queue ---
        System.out.println("-- Error Handling --");
        System.out.println("Trying to dequeue from an empty queue...");
        try {
            queue.dequeue();
        } catch (IllegalStateException e) {
            System.out.println("  Caught expected exception: " + e.getMessage());
        }

        System.out.println("Trying to peek at an empty queue...");
        try {
            queue.peek();
        } catch (IllegalStateException e) {
            System.out.println("  Caught expected exception: " + e.getMessage());
        }
        System.out.println();

        // --- practical example: print job queue ---
        System.out.println("-- Practical Example: Print Job Queue --");
        System.out.println("A queue is perfect for scheduling tasks in the order they arrive.");
        Queue<String> printQueue = new Queue<>();

        printQueue.enqueue("Document_A.pdf");
        printQueue.enqueue("Photo_B.png");
        printQueue.enqueue("Report_C.docx");

        System.out.println("Print jobs queued: Document_A.pdf, Photo_B.png, Report_C.docx");
        System.out.println("Processing print jobs (FIFO order):");
        while (!printQueue.isEmpty()) {
            System.out.println("  Printing: " + printQueue.dequeue());
        }
        System.out.println();

        System.out.println("=== End of Queue Demo ===");
    }
}
