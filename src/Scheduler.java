import java.util.*;
import java.util.concurrent.*;

/**
 * Submits tasks to a fixed thread pool in the given order and returns the makespan.
 * The pool's FIFO work queue means the submission order is the dispatch order, so
 * "scheduling" here is purely the choice of that order.
 */
public class Scheduler {

    public static double run(List<Task> tasks, int numThreads) throws InterruptedException {
        ExecutorService pool = Executors.newFixedThreadPool(numThreads);
        // start all workers before the clock starts
        CountDownLatch ready = new CountDownLatch(numThreads);
        for (int i = 0; i < numThreads; i++) pool.submit(ready::countDown);
        ready.await();

        long start = System.nanoTime();
        for (Task t : tasks) pool.submit(t::execute);
        pool.shutdown();
        if (!pool.awaitTermination(1, TimeUnit.HOURS)) throw new IllegalStateException("tasks did not finish");
        return (System.nanoTime() - start) / 1e6;
    }

    /** Orders a copy of the task list according to the named policy. */
    public static List<Task> order(String policy, List<Task> original, long seed) {
        List<Task> tasks = new ArrayList<>();
        for (Task t : original) tasks.add(t.copy());
        switch (policy) {
            case "FIFO":       break;                                            // arrival order
            case "RANDOM":     Collections.shuffle(tasks, new Random(seed)); break;
            case "ML_LPT":     tasks.sort(Comparator.comparingDouble((Task t) -> t.predictedRuntimeMs).reversed()); break;
            case "ORACLE_LPT": tasks.sort(Comparator.comparingDouble((Task t) -> t.profiledRuntimeMs).reversed()); break;
            default: throw new IllegalArgumentException("unknown policy " + policy);
        }
        return tasks;
    }
}
