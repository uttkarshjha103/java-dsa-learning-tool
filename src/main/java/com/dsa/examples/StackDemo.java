package com.dsa.examples;

import com.dsa.datastructures.linear.Stack;

/**
 * Demonstration of the Stack data structure.
 *
 * This class shows how a Stack works using the LIFO (Last-In-First-Out)
 * principle. Each operation is shown with printed output so you can
 * follow along and understand what's happening at each step.
 *
 * Run this class to see the Stack in action:
 *   java -cp bin com.dsa.examples.StackDemo
 */
public class StackDemo {

    public static void main(String[] args) {
        System.out.println("=== Stack Demo ===");
        System.out.println("A Stack follows LIFO: Last-In, First-Out.");
        System.out.println("Think of a stack of plates — you add and remove from the top.\n");

        Stack<Integer> stack = new Stack<>();

        // --- isEmpty on a fresh stack ---
        System.out.println("-- isEmpty --");
        System.out.println("New stack created. Is it empty? " + stack.isEmpty()); // true
        System.out.println("Size: " + stack.size());                              // 0
        System.out.println();

        // --- push: add elements to the top ---
        System.out.println("-- push --");
        System.out.println("Pushing 10 onto the stack...");
        stack.push(10);
        System.out.println("  Stack size is now: " + stack.size());   // 1

        System.out.println("Pushing 20 onto the stack...");
        stack.push(20);
        System.out.println("  Stack size is now: " + stack.size());   // 2

        System.out.println("Pushing 30 onto the stack...");
        stack.push(30);
        System.out.println("  Stack size is now: " + stack.size());   // 3

        System.out.println("Is the stack empty now? " + stack.isEmpty()); // false
        System.out.println();

        // --- peek: look at the top without removing it ---
        System.out.println("-- peek --");
        System.out.println("Peeking at the top element (does NOT remove it): " + stack.peek()); // 30
        System.out.println("Size after peek: " + stack.size()); // still 3
        System.out.println();

        // --- pop: remove elements from the top (LIFO order) ---
        System.out.println("-- pop --");
        System.out.println("Popping elements one by one (expect 30, 20, 10 — reverse of push order):");

        int first = stack.pop();
        System.out.println("  Popped: " + first + "  | Size now: " + stack.size()); // 30, size 2

        int second = stack.pop();
        System.out.println("  Popped: " + second + "  | Size now: " + stack.size()); // 20, size 1

        int third = stack.pop();
        System.out.println("  Popped: " + third + "  | Size now: " + stack.size()); // 10, size 0

        System.out.println("Stack empty after all pops? " + stack.isEmpty()); // true
        System.out.println();

        // --- error handling: pop/peek on empty stack ---
        System.out.println("-- Error Handling --");
        System.out.println("Trying to pop from an empty stack...");
        try {
            stack.pop();
        } catch (IllegalStateException e) {
            System.out.println("  Caught expected exception: " + e.getMessage());
        }

        System.out.println("Trying to peek at an empty stack...");
        try {
            stack.peek();
        } catch (IllegalStateException e) {
            System.out.println("  Caught expected exception: " + e.getMessage());
        }
        System.out.println();

        // --- practical example: reverse a string using a stack ---
        System.out.println("-- Practical Example: Reverse a String --");
        System.out.println("A stack is great for reversing things because of LIFO.");
        String original = "Hello";
        Stack<Character> charStack = new Stack<>();

        // Push each character onto the stack
        for (char c : original.toCharArray()) {
            charStack.push(c);
        }

        // Pop characters off — they come out in reverse order
        StringBuilder reversed = new StringBuilder();
        while (!charStack.isEmpty()) {
            reversed.append(charStack.pop());
        }

        System.out.println("  Original : " + original);
        System.out.println("  Reversed : " + reversed);
        System.out.println();

        System.out.println("=== End of Stack Demo ===");
    }
}
