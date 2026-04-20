package com.dsa.algorithms.sorting;

/**
 * Merge Sort algorithm implementation.
 *
 * <p>Merge Sort is a divide-and-conquer algorithm. It recursively splits the
 * array in half, sorts each half, then merges the two sorted halves back
 * together. The merge step is the key: it combines two sorted sub-arrays into
 * one sorted array in linear time.
 *
 * <p>Time Complexity:
 * <ul>
 *   <li>Best Case:    O(n log n)</li>
 *   <li>Average Case: O(n log n)</li>
 *   <li>Worst Case:   O(n log n) — consistent regardless of input order</li>
 * </ul>
 *
 * <p>Space Complexity: O(n) — requires auxiliary arrays during the merge step
 *
 * <p>Stability: Stable — equal elements maintain their relative order
 *
 * <p>Key advantage: guaranteed O(n log n) performance; preferred for linked
 * lists and external sorting where random access is expensive.
 */
public class MergeSort {

    /**
     * Sorts the given integer array in non-decreasing order using Merge Sort.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n log n)
     * Space Complexity: O(n)
     */
    public static void sort(int[] arr) {
        if (arr == null || arr.length <= 1) return;
        mergeSort(arr, 0, arr.length - 1);
    }

    /**
     * Sorts the array using Merge Sort while printing each step to stdout.
     *
     * <p>Intended for educational use — shows each divide and merge operation
     * so learners can follow the recursion tree.
     *
     * @param arr the array to sort (modified in place)
     *
     * Time Complexity:  O(n log n)
     * Space Complexity: O(n)
     */
    public static void sortWithSteps(int[] arr) {
        if (arr == null || arr.length <= 1) {
            System.out.println("Array has 0 or 1 elements — already sorted.");
            return;
        }

        System.out.println("=== Merge Sort ===");
        System.out.println("Initial: " + arrayToString(arr));
        mergeSortWithSteps(arr, 0, arr.length - 1, 0);
        System.out.println("Sorted:  " + arrayToString(arr));
    }

    // -------------------------------------------------------------------------
    // Private recursive helpers
    // -------------------------------------------------------------------------

    /**
     * Recursively divides and sorts arr[left..right].
     *
     * Time Complexity: O(n log n)
     * Space Complexity: O(n) auxiliary
     */
    private static void mergeSort(int[] arr, int left, int right) {
        if (left >= right) return; // base case: single element

        int mid = left + (right - left) / 2; // avoids integer overflow
        mergeSort(arr, left, mid);
        mergeSort(arr, mid + 1, right);
        merge(arr, left, mid, right);
    }

    /**
     * Merges two sorted sub-arrays arr[left..mid] and arr[mid+1..right].
     *
     * Time Complexity: O(n) where n = right - left + 1
     * Space Complexity: O(n) for the temporary arrays
     */
    private static void merge(int[] arr, int left, int mid, int right) {
        int leftSize = mid - left + 1;
        int rightSize = right - mid;

        // Copy data into temporary arrays
        int[] leftArr = new int[leftSize];
        int[] rightArr = new int[rightSize];
        System.arraycopy(arr, left, leftArr, 0, leftSize);
        System.arraycopy(arr, mid + 1, rightArr, 0, rightSize);

        // Merge the two halves back into arr[left..right]
        int i = 0, j = 0, k = left;
        while (i < leftSize && j < rightSize) {
            if (leftArr[i] <= rightArr[j]) {
                arr[k++] = leftArr[i++];
            } else {
                arr[k++] = rightArr[j++];
            }
        }

        // Copy any remaining elements
        while (i < leftSize) arr[k++] = leftArr[i++];
        while (j < rightSize) arr[k++] = rightArr[j++];
    }

    private static void mergeSortWithSteps(int[] arr, int left, int right, int depth) {
        if (left >= right) return;

        String indent = "  ".repeat(depth);
        int mid = left + (right - left) / 2;

        System.out.printf("%sDivide [%d..%d] into [%d..%d] and [%d..%d]%n",
                indent, left, right, left, mid, mid + 1, right);

        mergeSortWithSteps(arr, left, mid, depth + 1);
        mergeSortWithSteps(arr, mid + 1, right, depth + 1);

        System.out.printf("%sMerge  [%d..%d] and [%d..%d]%n",
                indent, left, mid, mid + 1, right);
        merge(arr, left, mid, right);
        System.out.printf("%sResult: %s%n", indent, subArrayToString(arr, left, right));
    }

    // -------------------------------------------------------------------------
    // Helpers
    // -------------------------------------------------------------------------

    private static String arrayToString(int[] arr) {
        return subArrayToString(arr, 0, arr.length - 1);
    }

    private static String subArrayToString(int[] arr, int from, int to) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = from; i <= to; i++) {
            sb.append(arr[i]);
            if (i < to) sb.append(", ");
        }
        sb.append("]");
        return sb.toString();
    }
}
