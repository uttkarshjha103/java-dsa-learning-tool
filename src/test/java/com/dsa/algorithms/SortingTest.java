package com.dsa.algorithms;

import com.dsa.algorithms.sorting.BubbleSort;
import com.dsa.algorithms.sorting.SelectionSort;
import com.dsa.algorithms.sorting.InsertionSort;
import com.dsa.algorithms.sorting.MergeSort;
import com.dsa.algorithms.sorting.QuickSort;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

import java.util.Arrays;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for all five sorting algorithm implementations:
 * BubbleSort, SelectionSort, InsertionSort, MergeSort, QuickSort.
 *
 * <p>Each algorithm is tested against the same set of cases:
 * <ul>
 *   <li>null input (no-op)</li>
 *   <li>empty array</li>
 *   <li>single element</li>
 *   <li>already sorted</li>
 *   <li>reverse sorted</li>
 *   <li>array with duplicates</li>
 *   <li>all identical elements</li>
 *   <li>random / unsorted array</li>
 *   <li>two elements</li>
 *   <li>negative numbers</li>
 * </ul>
 *
 * <p>Validates Requirements 4.1, 4.2, 4.3 (AC: sorting works correctly on
 * integer arrays) and design Properties 3.4.1 (sorted order) and 3.4.2
 * (permutation preservation).
 */
public class SortingTest {

    // =========================================================================
    // Functional interface for a sort algorithm
    // =========================================================================

    @FunctionalInterface
    interface SortAlgorithm {
        void sort(int[] arr);
        default String name() { return "unknown"; }
    }

    // =========================================================================
    // Parameterized source — all five algorithms
    // =========================================================================

    static Stream<SortAlgorithm> allAlgorithms() {
        return Stream.of(
            wrap(BubbleSort::sort,    "BubbleSort"),
            wrap(SelectionSort::sort, "SelectionSort"),
            wrap(InsertionSort::sort, "InsertionSort"),
            wrap(MergeSort::sort,     "MergeSort"),
            wrap(QuickSort::sort,     "QuickSort")
        );
    }

    private static SortAlgorithm wrap(SortAlgorithm algo, String label) {
        return new SortAlgorithm() {
            @Override public void sort(int[] arr) { algo.sort(arr); }
            @Override public String toString() { return label; }
        };
    }

    // =========================================================================
    // Helper
    // =========================================================================

    /** Returns a copy of arr sorted by Java's built-in sort (ground truth). */
    private int[] expected(int[] arr) {
        int[] copy = Arrays.copyOf(arr, arr.length);
        Arrays.sort(copy);
        return copy;
    }

    // =========================================================================
    // Tests — parameterized over all algorithms
    // =========================================================================

    @ParameterizedTest(name = "{0} — null input")
    @MethodSource("allAlgorithms")
    void testNullInput(SortAlgorithm algo) {
        // Should not throw
        assertDoesNotThrow(() -> algo.sort(null));
    }

    @ParameterizedTest(name = "{0} — empty array")
    @MethodSource("allAlgorithms")
    void testEmptyArray(SortAlgorithm algo) {
        int[] arr = {};
        algo.sort(arr);
        assertArrayEquals(new int[]{}, arr);
    }

    @ParameterizedTest(name = "{0} — single element")
    @MethodSource("allAlgorithms")
    void testSingleElement(SortAlgorithm algo) {
        int[] arr = {42};
        algo.sort(arr);
        assertArrayEquals(new int[]{42}, arr);
    }

    @ParameterizedTest(name = "{0} — two elements, already sorted")
    @MethodSource("allAlgorithms")
    void testTwoElementsSorted(SortAlgorithm algo) {
        int[] arr = {1, 2};
        algo.sort(arr);
        assertArrayEquals(new int[]{1, 2}, arr);
    }

    @ParameterizedTest(name = "{0} — two elements, reverse sorted")
    @MethodSource("allAlgorithms")
    void testTwoElementsReverse(SortAlgorithm algo) {
        int[] arr = {2, 1};
        algo.sort(arr);
        assertArrayEquals(new int[]{1, 2}, arr);
    }

    @ParameterizedTest(name = "{0} — already sorted")
    @MethodSource("allAlgorithms")
    void testAlreadySorted(SortAlgorithm algo) {
        int[] arr = {1, 2, 3, 4, 5};
        algo.sort(arr);
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    @ParameterizedTest(name = "{0} — reverse sorted")
    @MethodSource("allAlgorithms")
    void testReverseSorted(SortAlgorithm algo) {
        int[] arr = {5, 4, 3, 2, 1};
        algo.sort(arr);
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    @ParameterizedTest(name = "{0} — duplicates")
    @MethodSource("allAlgorithms")
    void testWithDuplicates(SortAlgorithm algo) {
        int[] arr = {3, 1, 4, 1, 5, 9, 2, 6, 5, 3};
        int[] exp = expected(arr);
        algo.sort(arr);
        assertArrayEquals(exp, arr);
    }

    @ParameterizedTest(name = "{0} — all identical elements")
    @MethodSource("allAlgorithms")
    void testAllIdentical(SortAlgorithm algo) {
        int[] arr = {7, 7, 7, 7, 7};
        algo.sort(arr);
        assertArrayEquals(new int[]{7, 7, 7, 7, 7}, arr);
    }

    @ParameterizedTest(name = "{0} — random unsorted array")
    @MethodSource("allAlgorithms")
    void testRandomArray(SortAlgorithm algo) {
        int[] arr = {64, 25, 12, 22, 11};
        int[] exp = expected(arr);
        algo.sort(arr);
        assertArrayEquals(exp, arr);
    }

    @ParameterizedTest(name = "{0} — negative numbers")
    @MethodSource("allAlgorithms")
    void testNegativeNumbers(SortAlgorithm algo) {
        int[] arr = {-3, -1, -7, -4, -2};
        int[] exp = expected(arr);
        algo.sort(arr);
        assertArrayEquals(exp, arr);
    }

    @ParameterizedTest(name = "{0} — mixed positive and negative")
    @MethodSource("allAlgorithms")
    void testMixedPositiveNegative(SortAlgorithm algo) {
        int[] arr = {3, -2, 0, -5, 8, 1};
        int[] exp = expected(arr);
        algo.sort(arr);
        assertArrayEquals(exp, arr);
    }

    @ParameterizedTest(name = "{0} — larger array")
    @MethodSource("allAlgorithms")
    void testLargerArray(SortAlgorithm algo) {
        int[] arr = {38, 27, 43, 3, 9, 82, 10, 17, 55, 1, 99, 4};
        int[] exp = expected(arr);
        algo.sort(arr);
        assertArrayEquals(exp, arr);
    }

    // =========================================================================
    // Algorithm-specific smoke tests for sortWithSteps (no exception expected)
    // =========================================================================

    @Test
    void testBubbleSortWithStepsDoesNotThrow() {
        int[] arr = {5, 3, 1, 4, 2};
        assertDoesNotThrow(() -> BubbleSort.sortWithSteps(arr));
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    @Test
    void testSelectionSortWithStepsDoesNotThrow() {
        int[] arr = {5, 3, 1, 4, 2};
        assertDoesNotThrow(() -> SelectionSort.sortWithSteps(arr));
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    @Test
    void testInsertionSortWithStepsDoesNotThrow() {
        int[] arr = {5, 3, 1, 4, 2};
        assertDoesNotThrow(() -> InsertionSort.sortWithSteps(arr));
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    @Test
    void testMergeSortWithStepsDoesNotThrow() {
        int[] arr = {5, 3, 1, 4, 2};
        assertDoesNotThrow(() -> MergeSort.sortWithSteps(arr));
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    @Test
    void testQuickSortWithStepsDoesNotThrow() {
        int[] arr = {5, 3, 1, 4, 2};
        assertDoesNotThrow(() -> QuickSort.sortWithSteps(arr));
        assertArrayEquals(new int[]{1, 2, 3, 4, 5}, arr);
    }

    // =========================================================================
    // Boundary value edge cases
    // =========================================================================

    @ParameterizedTest(name = "{0} — Integer.MIN_VALUE and MAX_VALUE")
    @MethodSource("allAlgorithms")
    void testIntegerBoundaryValues(SortAlgorithm algo) {
        int[] arr = {Integer.MAX_VALUE, 0, Integer.MIN_VALUE, 1, -1};
        int[] exp = expected(arr);
        algo.sort(arr);
        assertArrayEquals(exp, arr);
    }

    @ParameterizedTest(name = "{0} — array of zeros")
    @MethodSource("allAlgorithms")
    void testAllZeros(SortAlgorithm algo) {
        int[] arr = {0, 0, 0, 0};
        algo.sort(arr);
        assertArrayEquals(new int[]{0, 0, 0, 0}, arr);
    }
}
