package com.dsa.examples;

import com.dsa.algorithms.sorting.BubbleSort;
import com.dsa.algorithms.sorting.SelectionSort;
import com.dsa.algorithms.sorting.InsertionSort;
import com.dsa.algorithms.sorting.MergeSort;
import com.dsa.algorithms.sorting.QuickSort;

import java.util.Arrays;

/**
 * Demonstrates all five sorting algorithm implementations on the same input.
 *
 * <p>Run with:
 * <pre>
 *   javac -d bin src/main/java/com/dsa/algorithms/sorting/*.java \
 *               src/main/java/com/dsa/examples/SortingDemo.java
 *   java -cp bin com.dsa.examples.SortingDemo
 * </pre>
 */
public class SortingDemo {

    public static void main(String[] args) {
        int[] original = {64, 25, 12, 22, 11, 90, 3, 47, 55, 8};

        System.out.println("╔══════════════════════════════════════════════╗");
        System.out.println("║          Sorting Algorithms Demo             ║");
        System.out.println("╚══════════════════════════════════════════════╝");
        System.out.println();
        System.out.println("Input array: " + Arrays.toString(original));
        System.out.println();

        // ── Basic O(n²) algorithms ──────────────────────────────────────────

        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("1. Bubble Sort  |  O(n²) time  |  O(1) space  |  Stable");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        int[] arr = Arrays.copyOf(original, original.length);
        BubbleSort.sort(arr);
        System.out.println("   Result: " + Arrays.toString(arr));
        System.out.println();

        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("2. Selection Sort  |  O(n²) time  |  O(1) space  |  Not stable");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        arr = Arrays.copyOf(original, original.length);
        SelectionSort.sort(arr);
        System.out.println("   Result: " + Arrays.toString(arr));
        System.out.println();

        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("3. Insertion Sort  |  O(n²) time  |  O(1) space  |  Stable");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        arr = Arrays.copyOf(original, original.length);
        InsertionSort.sort(arr);
        System.out.println("   Result: " + Arrays.toString(arr));
        System.out.println();

        // ── Advanced O(n log n) algorithms ──────────────────────────────────

        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("4. Merge Sort  |  O(n log n) time  |  O(n) space  |  Stable");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        arr = Arrays.copyOf(original, original.length);
        MergeSort.sort(arr);
        System.out.println("   Result: " + Arrays.toString(arr));
        System.out.println();

        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        System.out.println("5. Quick Sort  |  O(n log n) avg time  |  O(log n) space  |  Not stable");
        System.out.println("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
        arr = Arrays.copyOf(original, original.length);
        QuickSort.sort(arr);
        System.out.println("   Result: " + Arrays.toString(arr));
        System.out.println();

        // ── Step-by-step walkthrough on a small array ────────────────────────

        System.out.println("╔══════════════════════════════════════════════╗");
        System.out.println("║     Step-by-Step Walkthrough (small input)   ║");
        System.out.println("╚══════════════════════════════════════════════╝");
        int[] small = {5, 3, 8, 1, 4};
        System.out.println("Input: " + Arrays.toString(small));
        System.out.println();

        BubbleSort.sortWithSteps(Arrays.copyOf(small, small.length));
        System.out.println();
        SelectionSort.sortWithSteps(Arrays.copyOf(small, small.length));
        System.out.println();
        InsertionSort.sortWithSteps(Arrays.copyOf(small, small.length));
        System.out.println();
        MergeSort.sortWithSteps(Arrays.copyOf(small, small.length));
        System.out.println();
        QuickSort.sortWithSteps(Arrays.copyOf(small, small.length));

        // ── Complexity summary ───────────────────────────────────────────────

        System.out.println();
        System.out.println("╔══════════════════════════════════════════════════════════════════╗");
        System.out.println("║                  Complexity Summary                              ║");
        System.out.println("╠══════════════════╦═══════════╦═══════════╦══════════╦═══════════╣");
        System.out.println("║ Algorithm        ║ Best      ║ Average   ║ Worst    ║ Space     ║");
        System.out.println("╠══════════════════╬═══════════╬═══════════╬══════════╬═══════════╣");
        System.out.println("║ Bubble Sort      ║ O(n)      ║ O(n²)     ║ O(n²)    ║ O(1)      ║");
        System.out.println("║ Selection Sort   ║ O(n²)     ║ O(n²)     ║ O(n²)    ║ O(1)      ║");
        System.out.println("║ Insertion Sort   ║ O(n)      ║ O(n²)     ║ O(n²)    ║ O(1)      ║");
        System.out.println("║ Merge Sort       ║ O(n log n)║ O(n log n)║ O(n logn)║ O(n)      ║");
        System.out.println("║ Quick Sort       ║ O(n log n)║ O(n log n)║ O(n²)    ║ O(log n)  ║");
        System.out.println("╚══════════════════╩═══════════╩═══════════╩══════════╩═══════════╝");
    }
}
