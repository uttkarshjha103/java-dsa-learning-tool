package com.dsa.algorithms.sorting;

/**
 * Bubble Sort algorithm implementation.
 *
 * <p>Bubble Sort repeatedly steps through the array, compares adjacent elements,
 * and swaps them if they are in the wrong order. The largest unsorted element
 * "bubbles up" to its correct position on each pass.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(n)   — already sorted (with early-exit optimization)</li>
 *   <li>Average Case: O(n²)</li>
 *   <li>Worst Case:   O(n²)  — reverse sorted</li>
 * </ul>
 *
 * <p>Space Complexity: O(1) — in-place sort, no extra memory needed
 *
 * <p>Stability: Stable — equal elements maintain their relative order
 */
public class BubbleSort {

    /**
     * Sorts the given integer array in non-decreasing order using Bubble Sort.
     *
     * <p>Uses an early-exit flag: if no swaps occur during a full pass, the
     * array is already sorted and the algorithm stops early.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n²) worst/average, O(n) best
     * Space Complexity: O(1)
     */
    public static void sort(int[] arr) {
        if (arr == null || arr.length <= 1) return;

        int n = arr.length;
        for (int i = 0; i < n - 1; i++) {
            boolean swapped = false;

            // Each pass moves the largest unsorted element to position (n-1-i)
            for (int j = 0; j < n - 1 - i; j++) {
                if (arr[j] > arr[j + 1]) {
                    swap(arr, j, j + 1);
                    swapped = true;
                }
            }

            // Early exit: no swaps means the array is already sorted
            if (!swapped) break;
        }
    }

    /**
     * Sorts the array using Bubble Sort while printing each step to stdout.
     *
     * <p>Intended for educational use — shows the array state after every swap
     * so learners can follow the algorithm's progress.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n²) worst/average, O(n) best
     * Space Complexity: O(1)
     */
    public static void sortWithSteps(int[] arr) {
        if (arr == null || arr.length <= 1) {
            System.out.println("Array has 0 or 1 elements — already sorted.");
            return;
        }

        int n = arr.length;
        System.out.println("=== Bubble Sort ===");
        System.out.println("Initial: " + arrayToString(arr));

        for (int i = 0; i < n - 1; i++) {
            System.out.println("Pass " + (i + 1) + ":");
            boolean swapped = false;

            for (int j = 0; j < n - 1 - i; j++) {
                if (arr[j] > arr[j + 1]) {
                    System.out.printf("  Swap arr[%d]=%d and arr[%d]=%d%n",
                            j, arr[j], j + 1, arr[j + 1]);
                    swap(arr, j, j + 1);
                    swapped = true;
                    System.out.println("  Array: " + arrayToString(arr));
                }
            }

            if (!swapped) {
                System.out.println("  No swaps — array is sorted early.");
                break;
            }
        }

        System.out.println("Sorted: " + arrayToString(arr));
    }

    // -------------------------------------------------------------------------
    // Helpers
    // -------------------------------------------------------------------------

    private static void swap(int[] arr, int i, int j) {
        int temp = arr[i];
        arr[i] = arr[j];
        arr[j] = temp;
    }

    private static String arrayToString(int[] arr) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < arr.length; i++) {
            sb.append(arr[i]);
            if (i < arr.length - 1) sb.append(", ");
        }
        sb.append("]");
        return sb.toString();
    }
}
