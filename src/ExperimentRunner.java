import java.io.*;
import java.util.*;

/**
 * Real-hardware comparison of four dispatch orders on the evaluation task set:
 *   FIFO        arrival order (baseline)
 *   RANDOM      shuffled (seeded per trial)
 *   ML_LPT      longest *predicted* runtime first   (the ML scheduler)
 *   ORACLE_LPT  longest *measured* runtime first    (upper bound for any runtime predictor)
 *
 * Fairness: one JVM warm-up run first; every policy runs TRIALS times; the policy order is
 * rotated between trials so none systematically benefits from running later.
 *
 * Usage: java ExperimentRunner <eval_tasks.csv> <raw_out.csv> [threads...]
 */
public class ExperimentRunner {

    static final String[] POLICIES = {"FIFO", "RANDOM", "ML_LPT", "ORACLE_LPT"};
    static final int TRIALS = 7;

    public static void main(String[] args) throws Exception {
        List<Task> tasks = TaskLoader.loadTasks(args[0]);
        String out = args[1];
        int[] threadCounts = args.length > 2
                ? Arrays.stream(args, 2, args.length).mapToInt(Integer::parseInt).toArray()
                : new int[]{1, 2, 4, 8, 16};

        System.out.printf("%d tasks, %d hardware threads available%n", tasks.size(), Runtime.getRuntime().availableProcessors());
        Scheduler.run(Scheduler.order("FIFO", tasks, 0), 2);   // warm-up

        try (PrintWriter w = new PrintWriter(new FileWriter(out))) {
            w.println("policy,threads,trial,makespan_ms,cores_available");
            for (int threads : threadCounts) {
                for (int trial = 0; trial < TRIALS; trial++) {
                    for (int k = 0; k < POLICIES.length; k++) {
                        String p = POLICIES[(trial + k) % POLICIES.length];
                        double ms = Scheduler.run(Scheduler.order(p, tasks, 1000L * threads + trial), threads);
                        w.printf(Locale.ROOT, "%s,%d,%d,%.3f,%d%n", p, threads, trial, ms, Runtime.getRuntime().availableProcessors());
                    }
                }
                System.out.println("threads=" + threads + " done");
            }
        }
        System.out.println("Raw results -> " + out);
    }
}
