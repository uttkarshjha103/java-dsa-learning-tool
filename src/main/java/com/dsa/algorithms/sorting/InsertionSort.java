package com.dsa.algorithms.sorting;

/**
 * Insertion Sort algorithm implementation.
 *
 * <p>Insertion Sort builds the sorted array one element at a time. It takes
 * each element from the unsorted region and inserts it into its correct
 * position within the already-sorted region by shifting larger elements right.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(n)   — already sorted (no shifts needed)</li>
 *   <li>Average Case: O(n²)</li>
 *   <li>Worst Case:   O(n²)  — reverse sorted</li>
 * </ul>
 *
 * <p>Space Complexity: O(1) — in-place sort
 *
 * <p>Stability: Stable — equal elements maintain their relative order
 *
 * <p>Key advantage: efficient for small or nearly-sorted arrays; used as the
 * base case in hybrid sorts like Timsort.
 */
public class InsertionSort {

    /**
     * Sorts the given integer array in non-decreasing order using Insertion Sort.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n²) worst/average, O(n) best
     * Space Complexity: O(1)
     */
    public static void sort(int[] arr) {
        if (arr == null || arr.length <= 1) return;

        int n = arr.length;
        for (int i = 1; i < n; i++) {
            int key = arr[i]; // element to be inserted into the sorted region
            int j = i - 1;

            // Shift elements of arr[0..i-1] that are greater than key one position right
            while (j >= 0 && arr[j] > key) {
                arr[j + 1] = arr[j];
                j--;
            }

            // Place key in its correct sorted position
            arr[j + 1] = key;
        }
    }

    /**
     * Sorts the array using Insertion Sort while printing each step to stdout.
     *
     * <p>Intended for educational use — shows the key element being inserted
     * and how the sorted region grows with each pass.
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
        System.out.println("=== Insertion Sort ===");
        System.out.println("Initial: " + arrayToString(arr));

        for (int i = 1; i < n; i++) {
            int key = arr[i];
            int j = i - 1;
            System.out.printf("Pass %d: inserting key=%d into sorted region%n", i, key);

            while (j >= 0 && arr[j] > key) {
                System.out.printf("  Shift arr[%d]=%d right to arr[%d]%n", j, arr[j], j + 1);
                arr[j + 1] = arr[j];
                j--;
            }

            arr[j + 1] = key;
            System.out.printf("  Placed key=%d at index %d%n", key, j + 1);
            System.out.println("  Array: " + arrayToString(arr));
        }

        System.out.println("Sorted: " + arrayToString(arr));
    }

    // -------------------------------------------------------------------------
    // Helpers
    // -------------------------------------------------------------------------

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
