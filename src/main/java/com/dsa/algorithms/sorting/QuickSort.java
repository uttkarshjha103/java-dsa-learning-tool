package com.dsa.algorithms.sorting;

/**
 * Quick Sort algorithm implementation.
 *
 * <p>Quick Sort is a divide-and-conquer algorithm. It selects a "pivot" element
 * and partitions the array so that all elements less than the pivot come before
 * it and all elements greater come after it. It then recursively sorts the two
 * sub-arrays on either side of the pivot.
 *
 * <p>This implementation uses the last element as the pivot (Lomuto partition
 * scheme) for simplicity and educational clarity.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(n log n) — pivot always splits array evenly</li>
 *   <li>Average Case: O(n log n)</li>
 *   <li>Worst Case:   O(n²)     — pivot is always the smallest or largest element
 *                                  (e.g., already-sorted input with last-element pivot)</li>
 * </ul>
 *
 * <p>Space Complexity: O(log n) average — recursive call stack depth
 *
 * <p>Stability: Not stable — partitioning can change the relative order of equal elements
 *
 * <p>Key advantage: excellent cache performance and low constant factors make it
 * the fastest general-purpose sort in practice for most inputs.
 */
public class QuickSort {

    /**
     * Sorts the given integer array in non-decreasing order using Quick Sort.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n log n) average, O(n²) worst
     * Space Complexity: O(log n) average (call stack)
     */
    public static void sort(int[] arr) {
        if (arr == null || arr.length <= 1) return;
        quickSort(arr, 0, arr.length - 1);
    }

    /**
     * Sorts the array using Quick Sort while printing each step to stdout.
     *
     * <p>Intended for educational use — shows the pivot chosen, the partition
     * result, and the sub-arrays being recursively sorted.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n log n) average, O(n²) worst
     * Space Complexity: O(log n) average (call stack)
     */
    public static void sortWithSteps(int[] arr) {
        if (arr == null || arr.length <= 1) {
            System.out.println("Array has 0 or 1 elements — already sorted.");
            return;
        }

        System.out.println("=== Quick Sort ===");
        System.out.println("Initial: " + arrayToString(arr));
        quickSortWithSteps(arr, 0, arr.length - 1, 0);
        System.out.println("Sorted:  " + arrayToString(arr));
    }

    // -------------------------------------------------------------------------
    // Private recursive helpers
    // -------------------------------------------------------------------------

    /**
     * Recursively sorts arr[low..high] using the Lomuto partition scheme.
     *
     * Time Complexity: O(n log n) average
     */
    private static void quickSort(int[] arr, int low, int high) {
        if (low >= high) return; // base case: 0 or 1 elements

        int pivotIndex = partition(arr, low, high);
        quickSort(arr, low, pivotIndex - 1);
        quickSort(arr, pivotIndex + 1, high);
    }

    /**
     * Partitions arr[low..high] around the last element as pivot.
     *
     * <p>After partitioning:
     * <ul>
     *   <li>All elements in arr[low..pivotIndex-1] are &lt;= pivot</li>
     *   <li>arr[pivotIndex] == pivot</li>
     *   <li>All elements in arr[pivotIndex+1..high] are &gt; pivot</li>
     * </ul>
     *
     * @return the final index of the pivot element
     *
     * Time Complexity: O(n) where n = high - low + 1
     * Space Complexity: O(1)
     */
    private static int partition(int[] arr, int low, int high) {
        int pivot = arr[high]; // choose last element as pivot
        int i = low - 1;       // index of the last element <= pivot

        for (int j = low; j < high; j++) {
            if (arr[j] <= pivot) {
                i++;
                swap(arr, i, j);
            }
        }

        // Place pivot in its correct sorted position
        swap(arr, i + 1, high);
        return i + 1;
    }

    private static void quickSortWithSteps(int[] arr, int low, int high, int depth) {
        if (low >= high) return;

        String indent = "  ".repeat(depth);
        int pivot = arr[high];
        System.out.printf("%sPartition [%d..%d], pivot=%d%n", indent, low, high, pivot);

        int pivotIndex = partition(arr, low, high);
        System.out.printf("%sPivot %d placed at index %d: %s%n",
                indent, pivot, pivotIndex, arrayToString(arr));

        quickSortWithSteps(arr, low, pivotIndex - 1, depth + 1);
        quickSortWithSteps(arr, pivotIndex + 1, high, depth + 1);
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
