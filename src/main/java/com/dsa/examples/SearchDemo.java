package com.dsa.examples;

import com.dsa.algorithms.searching.LinearSearch;
import com.dsa.algorithms.searching.BinarySearch;

import java.util.Arrays;

/**
 * Demonstrates the difference between Linear Search and Binary Search.
 *
 * <p>Key takeaways shown by this demo:
 * <ul>
 *   <li>Linear Search works on any array (sorted or unsorted) — O(n)</li>
 *   <li>Binary Search requires a sorted array but is much faster — O(log n)</li>
 *   <li>For large sorted arrays, Binary Search examines far fewer elements</li>
 * </ul>
 *
 * <p>Run with:
 * <pre>
 *   javac -d bin src/main/java/com/dsa/algorithms/searching/*.java \
 *               src/main/java/com/dsa/examples/SearchDemo.java
 *   java -cp bin com.dsa.examples.SearchDemo
 * </pre>
 */
public class SearchDemo {

    public static void main(String[] args) {
        System.out.println("╔══════════════════════════════════════════════╗");
        System.out.println("║         Searching Algorithms Demo            ║");
        System.out.println("╚══════════════════════════════════════════════╝");
        System.out.println();

        // ── 1. Linear Search on an unsorted array ───────────────────────────
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("1. Linear Search  |  O(n)  |  Works on ANY array");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");

        int[] unsorted = {64, 25, 12, 22, 11, 90, 3, 47, 55, 8};
        System.out.println("Array (unsorted): " + Arrays.toString(unsorted));
        System.out.println();

        // Found case
        int target = 47;
        int idx = LinearSearch.search(unsorted, target);
        System.out.printf("Search for %d → found at index %d%n", target, idx);

        // Not found case
        target = 99;
        idx = LinearSearch.search(unsorted, target);
        System.out.printf("Search for %d → %s%n", target, idx == -1 ? "not found (-1)" : "index " + idx);
        System.out.println();

        // Step-by-step walkthrough on a small array
        System.out.println("Step-by-step on [5, 3, 8, 1, 4], searching for 8:");
        LinearSearch.searchWithSteps(new int[]{5, 3, 8, 1, 4}, 8);
        System.out.println();

        // ── 2. Binary Search on a sorted array ──────────────────────────────
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("2. Binary Search  |  O(log n)  |  SORTED arrays only");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");

        int[] sorted = {3, 8, 11, 12, 22, 25, 47, 55, 64, 90};
        System.out.println("Array (sorted):   " + Arrays.toString(sorted));
        System.out.println();

        // Found case
        target = 47;
        idx = BinarySearch.search(sorted, target);
        System.out.printf("Search for %d → found at index %d%n", target, idx);

        // Not found case
        target = 99;
        idx = BinarySearch.search(sorted, target);
        System.out.printf("Search for %d → %s%n", target, idx == -1 ? "not found (-1)" : "index " + idx);
        System.out.println();

        // Step-by-step walkthrough
        System.out.println("Step-by-step on [1, 3, 5, 7, 9, 11, 13], searching for 7:");
        BinarySearch.searchWithSteps(new int[]{1, 3, 5, 7, 9, 11, 13}, 7);
        System.out.println();

        // ── 3. Side-by-side comparison on a large array ─────────────────────
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("3. Why Binary Search wins on large sorted arrays");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");

        int size = 1_000_000;
        int[] large = new int[size];
        for (int i = 0; i < size; i++) large[i] = i * 2; // 0, 2, 4, ..., 1999998

        int searchTarget = 999_998; // near the end

        long start = System.nanoTime();
        int linearResult = LinearSearch.search(large, searchTarget);
        long linearTime = System.nanoTime() - start;

        start = System.nanoTime();
        int binaryResult = BinarySearch.search(large, searchTarget);
        long binaryTime = System.nanoTime() - start;

        System.out.printf("Array size: %,d elements%n", size);
        System.out.printf("Target: %,d%n%n", searchTarget);
        System.out.printf("Linear Search → index %-8d  time: %,d ns%n", linearResult, linearTime);
        System.out.printf("Binary Search → index %-8d  time: %,d ns%n", binaryResult, binaryTime);
        System.out.println();
        System.out.printf("Binary Search was ~%.0fx faster%n",
                (double) linearTime / binaryTime);

        // ── 4. Complexity summary ────────────────────────────────────────────
        System.out.println();
        System.out.println("╔══════════════════════════════════════════════════════════════╗");
        System.out.println("║                  Complexity Summary                          ║");
        System.out.println("╠══════════════════╦═══════════╦═══════════╦═══════════════════╣");
        System.out.println("║ Algorithm        ║ Best      ║ Worst     ║ Requires Sorted?  ║");
        System.out.println("╠══════════════════╬═══════════╬═══════════╬═══════════════════╣");
        System.out.println("║ Linear Search    ║ O(1)      ║ O(n)      ║ No                ║");
        System.out.println("║ Binary Search    ║ O(1)      ║ O(log n)  ║ Yes               ║");
        System.out.println("╚══════════════════╩═══════════╩═══════════╩═══════════════════╝");
    }
}
