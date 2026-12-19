import java.io.*;
import java.util.*;

/**
 * Measures each task's runtime in isolation (one thread, after a JVM warm-up), taking the
 * median of REPEATS runs. Usage: java ProfileTasks <in.csv> <out.csv>
 * Output adds a profiled_runtime_ms column; ML training labels and the oracle both use it.
 */
public class ProfileTasks {
    static final int REPEATS = 3;

    public static void main(String[] args) throws Exception {
        List<Task> tasks = TaskLoader.loadTasks(args[0]);
        for (Task t : tasks) t.copy().execute();            // warm-up pass

        try (PrintWriter w = new PrintWriter(new FileWriter(args[1]))) {
            w.println("task_id,input_size,op_type,profiled_runtime_ms");
            for (Task t : tasks) {
                double[] runs = new double[REPEATS];
                for (int r = 0; r < REPEATS; r++) { Task c = t.copy(); c.execute(); runs[r] = c.actualRuntimeMs; }
                Arrays.sort(runs);
                w.printf(Locale.ROOT, "%d,%d,%s,%.3f%n", t.taskId, t.inputSize, t.opType, runs[REPEATS / 2]);
            }
        }
        System.out.println("Profiled " + tasks.size() + " tasks -> " + args[1]);
    }
}
