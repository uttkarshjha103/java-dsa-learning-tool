package com.dsa.datastructures.tree;

/**
 * Implementation of a Binary Search Tree (BST) data structure.
 *
 * A Binary Search Tree is a node-based binary tree where each node satisfies
 * the BST invariant: all values in the left subtree are strictly less than the
 * node's value, and all values in the right subtree are strictly greater.
 *
 * This property enables efficient average-case search, insert, and delete
 * operations. Performance degrades to O(n) in the worst case (a skewed tree),
 * which occurs when elements are inserted in sorted order.
 *
 * Time Complexities (average / worst):
 * - insert:    O(log n) / O(n)
 * - search:    O(log n) / O(n)
 * - delete:    O(log n) / O(n)
 * - inorder:   O(n)
 * - preorder:  O(n)
 * - postorder: O(n)
 *
 * Space Complexity: O(n) for storage; O(h) auxiliary stack space for recursive
 * operations, where h is the height of the tree.
 */
public class BinarySearchTree {

    private TreeNode root;

    /**
     * Inner class representing a single node in the BST.
     *
     * Each node stores an integer value and references to its left and right
     * child nodes. Leaf nodes have both children set to {@code null}.
     */
    private static class TreeNode {
        int value;
        TreeNode left;
        TreeNode right;

        /**
         * Constructs a new leaf node with the given value.
         *
         * @param value the integer value stored in this node
         */
        TreeNode(int value) {
            this.value = value;
            this.left = null;
            this.right = null;
        }
    }

    /**
     * Constructs an empty Binary Search Tree.
     */
    public BinarySearchTree() {
        this.root = null;
    }

    // -------------------------------------------------------------------------
    // Insert
    // -------------------------------------------------------------------------

    /**
     * Inserts a value into the BST while maintaining the BST invariant.
     *
     * Starting at the root, the algorithm compares the value against each node
     * and moves left (if smaller) or right (if larger) until an empty spot is
     * found. Duplicate values are ignored.
     *
     * @param value the integer value to insert
     *
     * Time Complexity:  O(log n) average, O(n) worst case (skewed tree)
     * Space Complexity: O(h) recursive call stack, where h is the tree height
     */
    public void insert(int value) {
        root = insertRec(root, value);
    }

    /**
     * Recursive helper that inserts a value into the subtree rooted at {@code node}.
     *
     * @param node  the current subtree root (may be {@code null})
     * @param value the value to insert
     * @return the (possibly new) root of the subtree after insertion
     */
    private TreeNode insertRec(TreeNode node, int value) {
        // Base case: found an empty slot — create a new leaf here
        if (node == null) {
            return new TreeNode(value);
        }

        if (value < node.value) {
            // Value belongs in the left subtree
            node.left = insertRec(node.left, value);
        } else if (value > node.value) {
            // Value belongs in the right subtree
            node.right = insertRec(node.right, value);
        }
        // value == node.value: duplicate — do nothing

        return node;
    }

    // -------------------------------------------------------------------------
    // Search
    // -------------------------------------------------------------------------

    /**
     * Searches for a value in the BST.
     *
     * Exploits the BST invariant to eliminate half the remaining tree at each
     * step, achieving O(log n) average-case performance.
     *
     * @param value the integer value to search for
     * @return {@code true} if the value exists in the tree, {@code false} otherwise
     *
     * Time Complexity:  O(log n) average, O(n) worst case (skewed tree)
     * Space Complexity: O(h) recursive call stack
     */
    public boolean search(int value) {
        return searchRec(root, value);
    }

    /**
     * Recursive helper that searches for a value in the subtree rooted at {@code node}.
     *
     * @param node  the current subtree root
     * @param value the value to find
     * @return {@code true} if found, {@code false} otherwise
     */
    private boolean searchRec(TreeNode node, int value) {
        // Base case: reached a null node — value not in tree
        if (node == null) {
            return false;
        }

        if (value == node.value) {
            return true;           // Found it
        } else if (value < node.value) {
            return searchRec(node.left, value);   // Search left subtree
        } else {
            return searchRec(node.right, value);  // Search right subtree
        }
    }

    // -------------------------------------------------------------------------
    // Delete
    // -------------------------------------------------------------------------

    /**
     * Removes a value from the BST while preserving the BST invariant.
     *
     * Three cases are handled:
     * <ol>
     *   <li><b>Leaf node</b> — simply remove it.</li>
     *   <li><b>One child</b> — replace the node with its only child.</li>
     *   <li><b>Two children</b> — replace the node's value with its in-order
     *       successor (smallest value in the right subtree), then delete the
     *       successor from the right subtree.</li>
     * </ol>
     *
     * If the value is not present, the tree is left unchanged.
     *
     * @param value the integer value to remove
     *
     * Time Complexity:  O(log n) average, O(n) worst case (skewed tree)
     * Space Complexity: O(h) recursive call stack
     */
    public void delete(int value) {
        root = deleteRec(root, value);
    }

    /**
     * Recursive helper that deletes a value from the subtree rooted at {@code node}.
     *
     * @param node  the current subtree root
     * @param value the value to delete
     * @return the (possibly updated) root of the subtree after deletion
     */
    private TreeNode deleteRec(TreeNode node, int value) {
        // Base case: value not found in tree
        if (node == null) {
            return null;
        }

        if (value < node.value) {
            // Target is in the left subtree
            node.left = deleteRec(node.left, value);
        } else if (value > node.value) {
            // Target is in the right subtree
            node.right = deleteRec(node.right, value);
        } else {
            // Found the node to delete — handle the three cases

            // Case 1 & 2: node has zero or one child
            if (node.left == null) {
                return node.right;  // Replace node with right child (or null)
            } else if (node.right == null) {
                return node.left;   // Replace node with left child
            }

            // Case 3: node has two children
            // Find the in-order successor: smallest value in the right subtree
            int successorValue = findMin(node.right);
            node.value = successorValue;  // Overwrite with successor value
            // Delete the successor from the right subtree
            node.right = deleteRec(node.right, successorValue);
        }

        return node;
    }

    /**
     * Returns the minimum value in the subtree rooted at {@code node}.
     *
     * In a BST the minimum is always the leftmost node.
     *
     * @param node the root of the subtree (must not be {@code null})
     * @return the minimum integer value in the subtree
     *
     * Time Complexity: O(h) where h is the height of the subtree
     */
    private int findMin(TreeNode node) {
        // Walk left until there is no more left child
        while (node.left != null) {
            node = node.left;
        }
        return node.value;
    }

    // -------------------------------------------------------------------------
    // Traversals
    // -------------------------------------------------------------------------

    /**
     * Prints all values in ascending (sorted) order using in-order traversal.
     *
     * In-order traversal visits nodes in the sequence: Left → Root → Right.
     * For a BST this always produces values in non-decreasing order, which is
     * useful for verifying the BST invariant.
     *
     * Example for tree {4, 2, 6, 1, 3}:
     * <pre>Output: 1 2 3 4 6</pre>
     *
     * Time Complexity:  O(n) — every node is visited exactly once
     * Space Complexity: O(h) recursive call stack
     */
    public void inorder() {
        System.out.print("Inorder (Left → Root → Right): ");
        inorderRec(root);
        System.out.println();
    }

    /**
     * Recursive helper for in-order traversal.
     *
     * @param node the current subtree root
     */
    private void inorderRec(TreeNode node) {
        if (node != null) {
            inorderRec(node.left);   // Visit left subtree first
            System.out.print(node.value + " ");
            inorderRec(node.right);  // Then right subtree
        }
    }

    /**
     * Prints all values using pre-order traversal (Root → Left → Right).
     *
     * Pre-order traversal visits the root before its subtrees. This order is
     * useful for copying or serializing a tree, since the root is always
     * encountered before its children.
     *
     * Example for tree {4, 2, 6, 1, 3}:
     * <pre>Output: 4 2 1 3 6</pre>
     *
     * Time Complexity:  O(n) — every node is visited exactly once
     * Space Complexity: O(h) recursive call stack
     */
    public void preorder() {
        System.out.print("Preorder (Root → Left → Right): ");
        preorderRec(root);
        System.out.println();
    }

    /**
     * Recursive helper for pre-order traversal.
     *
     * @param node the current subtree root
     */
    private void preorderRec(TreeNode node) {
        if (node != null) {
            System.out.print(node.value + " ");  // Visit root first
            preorderRec(node.left);
            preorderRec(node.right);
        }
    }

    /**
     * Prints all values using post-order traversal (Left → Right → Root).
     *
     * Post-order traversal visits both subtrees before the root. This order is
     * useful for deleting a tree or evaluating expression trees, since children
     * are always processed before their parent.
     *
     * Example for tree {4, 2, 6, 1, 3}:
     * <pre>Output: 1 3 2 6 4</pre>
     *
     * Time Complexity:  O(n) — every node is visited exactly once
     * Space Complexity: O(h) recursive call stack
     */
    public void postorder() {
        System.out.print("Postorder (Left → Right → Root): ");
        postorderRec(root);
        System.out.println();
    }

    /**
     * Recursive helper for post-order traversal.
     *
     * @param node the current subtree root
     */
    private void postorderRec(TreeNode node) {
        if (node != null) {
            postorderRec(node.left);
            postorderRec(node.right);
            System.out.print(node.value + " ");  // Visit root last
        }
    }

    // -------------------------------------------------------------------------
    // Utility
    // -------------------------------------------------------------------------

    /**
     * Returns {@code true} if the tree contains no nodes.
     *
     * @return {@code true} if empty, {@code false} otherwise
     *
     * Time Complexity: O(1)
     */
    public boolean isEmpty() {
        return root == null;
    }
}
