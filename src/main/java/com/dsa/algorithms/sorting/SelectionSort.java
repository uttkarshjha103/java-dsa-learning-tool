package com.dsa.algorithms.sorting;

/**
 * Selection Sort algorithm implementation.
 *
 * <p>Selection Sort divides the array into a sorted and an unsorted region.
 * On each pass it finds the minimum element in the unsorted region and swaps
 * it into the next position of the sorted region.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(n²) — always scans the full unsorted region</li>
 *   <li>Average Case: O(n²)</li>
 *   <li>Worst Case:   O(n²)</li>
 * </ul>
 *
 * <p>Space Complexity: O(1) — in-place sort
 *
 * <p>Stability: Not stable — swapping can change the relative order of equal elements
 *
 * <p>Key advantage: makes at most O(n) swaps, which is useful when writes are expensive.
 */
public class SelectionSort {

    /**
     * Sorts the given integer array in non-decreasing order using Selection Sort.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n²)
     * Space Complexity: O(1)
     */
    public static void sort(int[] arr) {
        if (arr == null || arr.length <= 1) return;

        int n = arr.length;
        for (int i = 0; i < n - 1; i++) {
            // Find the index of the minimum element in arr[i..n-1]
            int minIndex = i;
            for (int j = i + 1; j < n; j++) {
                if (arr[j] < arr[minIndex]) {
                    minIndex = j;
                }
            }

            // Swap the found minimum into position i
            if (minIndex != i) {
                swap(arr, i, minIndex);
            }
        }
    }

    /**
     * Sorts the array using Selection Sort while printing each step to stdout.
     *
     * <p>Intended for educational use — shows which element is selected as the
     * minimum on each pass and where it is placed.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n²)
     * Space Complexity: O(1)
     */
    public static void sortWithSteps(int[] arr) {
        if (arr == null || arr.length <= 1) {
            System.out.println("Array has 0 or 1 elements — already sorted.");
            return;
        }

        int n = arr.length;
        System.out.println("=== Selection Sort ===");
        System.out.println("Initial: " + arrayToString(arr));

        for (int i = 0; i < n - 1; i++) {
            int minIndex = i;
            for (int j = i + 1; j < n; j++) {
                if (arr[j] < arr[minIndex]) {
                    minIndex = j;
                }
            }

            System.out.printf("Pass %d: minimum in unsorted region is arr[%d]=%d%n",
                    i + 1, minIndex, arr[minIndex]);

            if (minIndex != i) {
                System.out.printf("  Swap arr[%d]=%d with arr[%d]=%d%n",
                        i, arr[i], minIndex, arr[minIndex]);
                swap(arr, i, minIndex);
                System.out.println("  Array: " + arrayToString(arr));
            } else {
                System.out.println("  Already in correct position — no swap needed.");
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
