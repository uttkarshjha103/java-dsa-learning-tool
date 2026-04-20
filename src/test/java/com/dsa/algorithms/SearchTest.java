package com.dsa.algorithms;

import com.dsa.algorithms.searching.LinearSearch;
import com.dsa.algorithms.searching.BinarySearch;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;

import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for LinearSearch and BinarySearch.
 *
 * <p>Both algorithms are tested against the same logical cases via a
 * parameterised test source. Additional tests cover Binary Search-specific
 * behaviour (sorted-array requirement, duplicate handling).
 *
 * <p>Validates Requirements AC 5.1, AC 5.2, AC 5.3 and design
 * Properties 3.5.1 (search correctness) and 3.5.2 (not-found returns -1).
 */
public class SearchTest {

    // =========================================================================
    // Functional interface for a search algorithm
    // =========================================================================

    @FunctionalInterface
    interface SearchAlgorithm {
        int search(int[] arr, int target);
    }

    // =========================================================================
    // Parameterised source — both algorithms
    // =========================================================================

    static Stream<SearchAlgorithm> bothAlgorithms() {
        return Stream.of(
            wrap(LinearSearch::search, "LinearSearch"),
            wrap(BinarySearch::search, "BinarySearch")
        );
    }

    private static SearchAlgorithm wrap(SearchAlgorithm algo, String label) {
        return new SearchAlgorithm() {
            @Override public int search(int[] arr, int target) { return algo.search(arr, target); }
            @Override public String toString() { return label; }
        };
    }

    // =========================================================================
    // Shared cases (both algorithms receive sorted arrays so Binary Search works)
    // =========================================================================

    @ParameterizedTest(name = "{0} — null input returns -1")
    @MethodSource("bothAlgorithms")
    void testNullInput(SearchAlgorithm algo) {
        assertEquals(-1, algo.search(null, 5));
    }

    @ParameterizedTest(name = "{0} — empty array returns -1")
    @MethodSource("bothAlgorithms")
    void testEmptyArray(SearchAlgorithm algo) {
        assertEquals(-1, algo.search(new int[]{}, 5));
    }

    @ParameterizedTest(name = "{0} — single element found")
    @MethodSource("bothAlgorithms")
    void testSingleElementFound(SearchAlgorithm algo) {
        int[] arr = {42};
        int idx = algo.search(arr, 42);
        assertEquals(0, idx);
    }

    @ParameterizedTest(name = "{0} — single element not found")
    @MethodSource("bothAlgorithms")
    void testSingleElementNotFound(SearchAlgorithm algo) {
        assertEquals(-1, algo.search(new int[]{42}, 7));
    }

    @ParameterizedTest(name = "{0} — target at start")
    @MethodSource("bothAlgorithms")
    void testFoundAtStart(SearchAlgorithm algo) {
        int[] arr = {1, 3, 5, 7, 9};
        int idx = algo.search(arr, 1);
        assertEquals(0, idx);
    }

    @ParameterizedTest(name = "{0} — target at end")
    @MethodSource("bothAlgorithms")
    void testFoundAtEnd(SearchAlgorithm algo) {
        int[] arr = {1, 3, 5, 7, 9};
        int idx = algo.search(arr, 9);
        assertEquals(4, idx);
    }

    @ParameterizedTest(name = "{0} — target in middle")
    @MethodSource("bothAlgorithms")
    void testFoundInMiddle(SearchAlgorithm algo) {
        int[] arr = {1, 3, 5, 7, 9};
        int idx = algo.search(arr, 5);
        assertEquals(2, idx);
    }

    @ParameterizedTest(name = "{0} — target not in array")
    @MethodSource("bothAlgorithms")
    void testNotFound(SearchAlgorithm algo) {
        int[] arr = {1, 3, 5, 7, 9};
        assertEquals(-1, algo.search(arr, 4));
    }

    @ParameterizedTest(name = "{0} — target smaller than all elements")
    @MethodSource("bothAlgorithms")
    void testTargetSmallerThanAll(SearchAlgorithm algo) {
        assertEquals(-1, algo.search(new int[]{10, 20, 30}, 5));
    }

    @ParameterizedTest(name = "{0} — target larger than all elements")
    @MethodSource("bothAlgorithms")
    void testTargetLargerThanAll(SearchAlgorithm algo) {
        assertEquals(-1, algo.search(new int[]{10, 20, 30}, 99));
    }

    @ParameterizedTest(name = "{0} — two-element array, first element")
    @MethodSource("bothAlgorithms")
    void testTwoElementFirst(SearchAlgorithm algo) {
        assertEquals(0, algo.search(new int[]{3, 7}, 3));
    }

    @ParameterizedTest(name = "{0} — two-element array, second element")
    @MethodSource("bothAlgorithms")
    void testTwoElementSecond(SearchAlgorithm algo) {
        assertEquals(1, algo.search(new int[]{3, 7}, 7));
    }

    @ParameterizedTest(name = "{0} — duplicates: returned index is valid")
    @MethodSource("bothAlgorithms")
    void testDuplicatesReturnValidIndex(SearchAlgorithm algo) {
        // Array has 5 at indices 1 and 3; any valid index is acceptable
        int[] arr = {2, 5, 6, 5, 9};
        // For binary search we need sorted input — use a sorted duplicate array
        int[] sorted = {2, 5, 5, 6, 9};
        int idx = algo.search(sorted, 5);
        assertTrue(idx >= 0 && idx < sorted.length,
                "Index should be within bounds, got: " + idx);
        assertEquals(5, sorted[idx],
                "Element at returned index should equal target");
    }

    @ParameterizedTest(name = "{0} — negative numbers")
    @MethodSource("bothAlgorithms")
    void testNegativeNumbers(SearchAlgorithm algo) {
        int[] arr = {-10, -5, -3, 0, 2};
        assertEquals(1, algo.search(arr, -5));
    }

    @ParameterizedTest(name = "{0} — all same elements, target present")
    @MethodSource("bothAlgorithms")
    void testAllSameElementsFound(SearchAlgorithm algo) {
        int[] arr = {7, 7, 7, 7};
        int idx = algo.search(arr, 7);
        assertTrue(idx >= 0 && idx < arr.length);
        assertEquals(7, arr[idx]);
    }

    @ParameterizedTest(name = "{0} — all same elements, target absent")
    @MethodSource("bothAlgorithms")
    void testAllSameElementsNotFound(SearchAlgorithm algo) {
        assertEquals(-1, algo.search(new int[]{7, 7, 7, 7}, 3));
    }

    // =========================================================================
    // LinearSearch-specific: works on unsorted arrays
    // =========================================================================

    @Test
    void linearSearch_unsortedArray_findsTarget() {
        // Linear search does not require sorted input
        int[] arr = {9, 3, 7, 1, 5};
        assertEquals(2, LinearSearch.search(arr, 7));
    }

    @Test
    void linearSearch_unsortedArray_returnsFirstOccurrence() {
        int[] arr = {4, 2, 4, 8, 4};
        // First occurrence of 4 is at index 0
        assertEquals(0, LinearSearch.search(arr, 4));
    }

    // =========================================================================
    // BinarySearch-specific: sorted-array contract (AC 5.2)
    // =========================================================================

    @Test
    void binarySearch_sortedArray_findsAllPositions() {
        int[] arr = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10};
        for (int i = 0; i < arr.length; i++) {
            int idx = BinarySearch.search(arr, arr[i]);
            assertEquals(arr[i], arr[idx],
                    "Expected arr[idx] == target for target=" + arr[i]);
        }
    }

    @Test
    void binarySearch_largeSortedArray_notFound() {
        int[] arr = new int[1000];
        for (int i = 0; i < arr.length; i++) arr[i] = i * 2; // 0, 2, 4, ...
        // Odd numbers are never in the array
        assertEquals(-1, BinarySearch.search(arr, 999));
    }

    @Test
    void binarySearch_largeSortedArray_found() {
        int[] arr = new int[1000];
        for (int i = 0; i < arr.length; i++) arr[i] = i * 2;
        int idx = BinarySearch.search(arr, 500);
        assertEquals(500, arr[idx]);
    }

    // =========================================================================
    // searchWithSteps smoke tests (both algorithms)
    // =========================================================================

    @Test
    void linearSearch_searchWithSteps_foundDoesNotThrow() {
        assertDoesNotThrow(() -> LinearSearch.searchWithSteps(new int[]{1, 3, 5, 7}, 5));
    }

    @Test
    void linearSearch_searchWithSteps_notFoundDoesNotThrow() {
        assertDoesNotThrow(() -> LinearSearch.searchWithSteps(new int[]{1, 3, 5, 7}, 99));
    }

    @Test
    void binarySearch_searchWithSteps_foundDoesNotThrow() {
        assertDoesNotThrow(() -> BinarySearch.searchWithSteps(new int[]{1, 3, 5, 7}, 5));
    }

    @Test
    void binarySearch_searchWithSteps_notFoundDoesNotThrow() {
        assertDoesNotThrow(() -> BinarySearch.searchWithSteps(new int[]{1, 3, 5, 7}, 99));
    }
}
