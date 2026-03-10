package com.dsa.examples;

import com.dsa.datastructures.linear.Stack;

/**
 * Demonstration of Stack data structure usage.
 * Shows basic stack operations and LIFO behavior.
 */
public class StackDemo {
    public static void main(String[] args) {
        System.out.println("=== Stack Demo ===\n");
        
        // Create a new stack
        Stack<String> stack = new Stack<>();
        System.out.println("Created an empty stack");
        System.out.println("Is empty? " + stack.isEmpty());
        System.out.println();
        
        // Push elements
        System.out.println("Pushing elements: Java, Python, C++");
        stack.push("Java");
        stack.push("Python");
        stack.push("C++");
        System.out.println("Stack size: " + stack.size());
        System.out.println();
        
        // Peek at top element
        System.out.println("Top element (peek): " + stack.peek());
        System.out.println("Stack size after peek: " + stack.size());
        System.out.println();
        
        // Pop elements (LIFO order)
        System.out.println("Popping all elements:");
        while (!stack.isEmpty()) {
            System.out.println("  Popped: " + stack.pop());
        }
        System.out.println();
        
        // Demonstrate LIFO with numbers
        System.out.println("Demonstrating LIFO with numbers:");
        Stack<Integer> numStack = new Stack<>();
        System.out.println("Pushing: 1, 2, 3, 4, 5");
        for (int i = 1; i <= 5; i++) {
            numStack.push(i);
        }
        
        System.out.println("Popping (Last-In-First-Out):");
        while (!numStack.isEmpty()) {
            System.out.print(numStack.pop() + " ");
        }
        System.out.println("\n");
        
        System.out.println("=== Demo Complete ===");
    }
}
