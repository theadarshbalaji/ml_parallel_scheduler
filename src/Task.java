import java.io.*;
import java.nio.file.*;
import java.util.Random;

/** One unit of real work: CPU (matrix multiply), IO (file write) or MIXED (half of each). */
public class Task {

    public final int taskId;
    public final int inputSize;
    public final String opType;
    public final double predictedRuntimeMs;   // from the ML model (0 if unknown)
    public final double profiledRuntimeMs;    // measured in isolation by ProfileTasks (0 if unknown)
    public volatile double actualRuntimeMs;   // measured during the last execute()

    public Task(int taskId, int inputSize, String opType, double predictedRuntimeMs, double profiledRuntimeMs) {
        this.taskId = taskId;
        this.inputSize = inputSize;
        this.opType = opType;
        this.predictedRuntimeMs = predictedRuntimeMs;
        this.profiledRuntimeMs = profiledRuntimeMs;
    }

    public Task copy() {
        return new Task(taskId, inputSize, opType, predictedRuntimeMs, profiledRuntimeMs);
    }

    private static volatile long sink;   // stops the JIT from optimising the work away

    private void cpuTask(int size) {
        int[][] a = new int[size][size], b = new int[size][size], c = new int[size][size];
        Random r = new Random(taskId);    // seeded: same work every run
        for (int i = 0; i < size; i++)
            for (int j = 0; j < size; j++) { a[i][j] = r.nextInt(10); b[i][j] = r.nextInt(10); }
        for (int i = 0; i < size; i++)
            for (int k = 0; k < size; k++) {
                int aik = a[i][k];
                for (int j = 0; j < size; j++) c[i][j] += aik * b[k][j];
            }
        sink = c[size - 1][size - 1];
    }

    private void ioTask(int size) {
        try {
            Path f = Files.createTempFile("sched_task_" + taskId + "_", ".txt");
            try (BufferedWriter w = Files.newBufferedWriter(f)) {
                for (int i = 0; i < size * 1000; i++) w.write("x\n");
            }
            Files.delete(f);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    public void execute() {
        long start = System.nanoTime();
        switch (opType) {
            case "CPU": cpuTask(inputSize); break;
            case "IO":  ioTask(inputSize); break;
            default:    cpuTask(inputSize / 2); ioTask(inputSize / 2); break;   // Mixed
        }
        actualRuntimeMs = (System.nanoTime() - start) / 1e6;
    }
}
