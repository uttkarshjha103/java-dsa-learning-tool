package com.dsa.algorithms.searching;

/**
 * Linear Search algorithm implementation.
 *
 * <p>Linear Search scans each element of the array one by one from left to
 * right until the target is found or the end of the array is reached.
 * It works on both sorted and unsorted arrays.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(1)  — target is the first element</li>
 *   <li>Average Case: O(n)</li>
 *   <li>Worst Case:   O(n)  — target is last or not present</li>
 * </ul>
 *
 * <p>Space Complexity: O(1) — no extra memory needed
 *
 * <p>Use when:
 * <ul>
 *   <li>The array is unsorted</li>
 *   <li>The array is small</li>
 *   <li>You only need to search once (sorting first would cost more)</li>
 * </ul>
 */
public class LinearSearch {

    /**
     * Searches for {@code target} in {@code arr} using a sequential scan.
     *
     * <p>Iterates from index 0 to {@code arr.length - 1} and returns the index
     * of the first occurrence of {@code target}. If the target appears more
     * than once, the index of the first match is returned.
     *
     * @param arr    the array to search (may be unsorted, must not be null)
     * @param target the value to find
     * @return the index of {@code target} in {@code arr}, or {@code -1} if not found
     *
     * Time Complexity:  O(n)
     * Space Complexity: O(1)
     */
    public static int search(int[] arr, int target) {
        if (arr == null) return -1;

        // Check each element in order — stop as soon as we find a match
        for (int i = 0; i < arr.length; i++) {
            if (arr[i] == target) {
                return i;
            }
        }

        // Target was not found in the array
        return -1;
    }

    /**
     * Searches for {@code target} while printing each comparison to stdout.
     *
     * <p>Intended for educational use — shows exactly which elements are
     * examined so learners can follow the algorithm step by step.
     *
     * @param arr    the array to search (may be unsorted, must not be null)
     * @param target the value to find
     * @return the index of {@code target} in {@code arr}, or {@code -1} if not found
     *
     * Time Complexity:  O(n)
     * Space Complexity: O(1)
     */
    public static int searchWithSteps(int[] arr, int target) {
        if (arr == null) return -1;

        System.out.println("=== Linear Search ===");
        System.out.println("Target: " + target);

        for (int i = 0; i < arr.length; i++) {
            System.out.printf("  Step %d: checking arr[%d] = %d%n", i + 1, i, arr[i]);
            if (arr[i] == target) {
                System.out.println("  Found " + target + " at index " + i);
                return i;
            }
        }

        System.out.println("  " + target + " not found in array.");
        return -1;
    }
}
