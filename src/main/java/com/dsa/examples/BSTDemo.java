package com.dsa.examples;

import com.dsa.datastructures.tree.BinarySearchTree;

/**
 * Demonstration of the BinarySearchTree data structure.
 *
 * This class walks through each operation with printed output so you can
 * follow along and understand what's happening at every step.
 *
 * Run this class to see the BST in action:
 *   java -cp bin com.dsa.examples.BSTDemo
 */
public class BSTDemo {

    public static void main(String[] args) {
        System.out.println("=== Binary Search Tree (BST) Demo ===");
        System.out.println("A BST stores values so that for every node:");
        System.out.println("  - All values in the LEFT subtree are SMALLER");
        System.out.println("  - All values in the RIGHT subtree are LARGER");
        System.out.println("This property makes search, insert, and delete O(log n) on average.\n");

        BinarySearchTree bst = new BinarySearchTree();

        // --- isEmpty on a fresh tree ---
        System.out.println("-- isEmpty --");
        System.out.println("New BST created. Is it empty? " + bst.isEmpty()); // true
        System.out.println();

        // --- insert ---
        System.out.println("-- insert (O(log n) average) --");
        System.out.println("Inserting values: 10, 5, 15, 3, 7, 12, 20");
        System.out.println("The resulting tree looks like:");
        System.out.println("          10");
        System.out.println("         /  \\");
        System.out.println("        5    15");
        System.out.println("       / \\  /  \\");
        System.out.println("      3   7 12  20");
        System.out.println();

        int[] values = {10, 5, 15, 3, 7, 12, 20};
        for (int v : values) {
            bst.insert(v);
            System.out.println("  insert(" + v + ")");
        }
        System.out.println("Is empty after inserts? " + bst.isEmpty()); // false
        System.out.println();

        // --- search ---
        System.out.println("-- search (O(log n) average) --");
        System.out.println("search(7)?  " + bst.search(7));   // true
        System.out.println("search(12)? " + bst.search(12));  // true
        System.out.println("search(99)? " + bst.search(99));  // false
        System.out.println("search(1)?  " + bst.search(1));   // false
        System.out.println();

        // --- traversals ---
        System.out.println("-- Traversals (O(n)) --");
        System.out.println("There are three standard ways to visit every node in a BST:\n");

        System.out.println("1. Inorder  (Left → Root → Right)");
        System.out.println("   Visits nodes in ASCENDING order — great for printing sorted values.");
        System.out.print("   ");
        bst.inorder();
        System.out.println();

        System.out.println("2. Preorder (Root → Left → Right)");
        System.out.println("   Visits the root BEFORE its children — useful for copying a tree.");
        System.out.print("   ");
        bst.preorder();
        System.out.println();

        System.out.println("3. Postorder (Left → Right → Root)");
        System.out.println("   Visits the root AFTER its children — useful for deleting a tree.");
        System.out.print("   ");
        bst.postorder();
        System.out.println();

        // --- delete: leaf node ---
        System.out.println("-- delete (O(log n) average) --");
        System.out.println("Case 1: Delete a LEAF node (no children)");
        System.out.println("  delete(3) — 3 is a leaf, simply remove it");
        bst.delete(3);
        System.out.print("  Inorder after delete(3): ");
        bst.inorder();
        System.out.println();

        // --- delete: node with one child ---
        System.out.println("Case 2: Delete a node with ONE child");
        System.out.println("  delete(12) — 12 has no children in this tree, acts like leaf removal");
        bst.delete(12);
        System.out.print("  Inorder after delete(12): ");
        bst.inorder();
        System.out.println();

        // --- delete: node with two children ---
        System.out.println("Case 3: Delete a node with TWO children");
        System.out.println("  delete(5) — 5 has children 7 (right only now)");
        System.out.println("  The in-order successor (7) replaces 5.");
        bst.delete(5);
        System.out.print("  Inorder after delete(5): ");
        bst.inorder();
        System.out.println();

        // --- delete: root ---
        System.out.println("Case 4: Delete the ROOT node");
        System.out.println("  delete(10) — root has two children (7 and 15)");
        System.out.println("  In-order successor (15's left subtree minimum) replaces 10.");
        bst.delete(10);
        System.out.print("  Inorder after delete(10): ");
        bst.inorder();
        System.out.println();

        // --- duplicate insert ---
        System.out.println("-- Duplicate insert --");
        System.out.println("Inserting 15 again (already in tree) — duplicates are ignored.");
        bst.insert(15);
        System.out.print("Inorder (unchanged): ");
        bst.inorder();
        System.out.println();

        // --- practical example: dictionary lookup ---
        System.out.println("-- Practical Example: Sorted Number Store --");
        System.out.println("BSTs are used in databases, file systems, and compilers.");
        System.out.println("Any time you need fast insert + sorted iteration, a BST is a good fit.\n");

        BinarySearchTree scores = new BinarySearchTree();
        int[] gameScores = {85, 92, 78, 95, 60, 88, 73};
        System.out.print("Inserting game scores: ");
        for (int s : gameScores) {
            System.out.print(s + " ");
            scores.insert(s);
        }
        System.out.println();
        System.out.print("Scores in sorted order: ");
        scores.inorder();
        System.out.println("Is score 95 in the tree? " + scores.search(95));
        System.out.println("Is score 100 in the tree? " + scores.search(100));
        System.out.println();

        System.out.println("=== End of BST Demo ===");
    }
}
