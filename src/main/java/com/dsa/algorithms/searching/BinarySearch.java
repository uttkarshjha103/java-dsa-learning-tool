package com.dsa.algorithms.searching;

/**
 * Binary Search algorithm implementation.
 *
 * <p>Binary Search works by repeatedly halving the search space. It compares
 * the target to the middle element of the current range: if equal, the index
 * is returned; if the target is smaller, the right half is discarded; if
 * larger, the left half is discarded. This continues until the target is found
 * or the search space is empty.
 *
 * <p><strong>Precondition:</strong> The input array MUST be sorted in
 * non-decreasing order. Passing an unsorted array produces undefined results.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(1)      — target is the middle element</li>
 *   <li>Average Case: O(log n)</li>
 *   <li>Worst Case:   O(log n)  — target not present</li>
 * </ul>
 *
 * <p>Space Complexity: O(1) — iterative implementation, no recursion stack
 *
 * <p>Use when:
 * <ul>
 *   <li>The array is already sorted</li>
 *   <li>The array is large (O(log n) vs O(n) matters)</li>
 *   <li>You need to search the same array multiple times</li>
 * </ul>
 */
public class BinarySearch {

    /**
     * Searches for {@code target} in the <em>sorted</em> array {@code arr}.
     *
     * <p>Uses an iterative two-pointer approach: {@code low} and {@code high}
     * define the current search window. On each iteration the window is halved
     * based on how the middle element compares to the target.
     *
     * <p>If the array contains duplicates, the index of <em>any</em> matching
     * element may be returned (not necessarily the first or last).
     *
     * @param arr    a sorted (non-decreasing) integer array; must not be null
     * @param target the value to find
     * @return the index of {@code target} in {@code arr}, or {@code -1} if not found
     *
     * Time Complexity:  O(log n)
     * Space Complexity: O(1)
     */
    public static int search(int[] arr, int target) {
        if (arr == null) return -1;

        int low = 0;
        int high = arr.length - 1;

        while (low <= high) {
            // Use (low + (high - low) / 2) to avoid integer overflow
            int mid = low + (high - low) / 2;

            if (arr[mid] == target) {
                // Found the target
                return mid;
            } else if (arr[mid] < target) {
                // Target is in the right half — discard left half
                low = mid + 1;
            } else {
                // Target is in the left half — discard right half
                high = mid - 1;
            }
        }

        // Search space exhausted — target not in array
        return -1;
    }

    /**
     * Searches for {@code target} while printing each step to stdout.
     *
     * <p>Intended for educational use — shows how the search window shrinks
     * on every iteration so learners can visualise the divide-and-conquer
     * nature of the algorithm.
     *
     * @param arr    a sorted (non-decreasing) integer array; must not be null
     * @param target the value to find
     * @return the index of {@code target} in {@code arr}, or {@code -1} if not found
     *
     * Time Complexity:  O(log n)
     * Space Complexity: O(1)
     */
    public static int searchWithSteps(int[] arr, int target) {
        if (arr == null) return -1;

        System.out.println("=== Binary Search ===");
        System.out.println("Target: " + target);

        int low = 0;
        int high = arr.length - 1;
        int step = 1;

        while (low <= high) {
            int mid = low + (high - low) / 2;
            System.out.printf("  Step %d: window [%d..%d], mid=%d, arr[mid]=%d%n",
                    step++, low, high, mid, arr[mid]);

            if (arr[mid] == target) {
                System.out.println("  Found " + target + " at index " + mid);
                return mid;
            } else if (arr[mid] < target) {
                System.out.println("  " + arr[mid] + " < " + target + " → search right half");
                low = mid + 1;
            } else {
                System.out.println("  " + arr[mid] + " > " + target + " → search left half");
                high = mid - 1;
            }
        }

        System.out.println("  " + target + " not found in array.");
        return -1;
    }
}
