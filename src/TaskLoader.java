import java.io.*;
import java.util.*;

/** Reads a task CSV by column name. Optional columns: predicted_runtime_ms, profiled_runtime_ms. */
public class TaskLoader {

    public static List<Task> loadTasks(String filename) throws IOException {
        List<Task> tasks = new ArrayList<>();
        try (BufferedReader br = new BufferedReader(new FileReader(filename))) {
            String[] header = br.readLine().trim().split(",");
            Map<String, Integer> col = new HashMap<>();
            for (int i = 0; i < header.length; i++) col.put(header[i].trim(), i);
            for (String req : new String[]{"task_id", "input_size", "op_type"})
                if (!col.containsKey(req)) throw new IOException(filename + " is missing column " + req);

            String line;
            while ((line = br.readLine()) != null) {
                if (line.isBlank()) continue;
                String[] p = line.split(",");
                tasks.add(new Task(
                        Integer.parseInt(p[col.get("task_id")].trim()),
                        Integer.parseInt(p[col.get("input_size")].trim()),
                        p[col.get("op_type")].trim(),
                        optional(p, col, "predicted_runtime_ms"),
                        optional(p, col, "profiled_runtime_ms")));
            }
        }
        return tasks;
    }

    private static double optional(String[] p, Map<String, Integer> col, String name) {
        Integer i = col.get(name);
        return (i == null || i >= p.length || p[i].isBlank()) ? 0.0 : Double.parseDouble(p[i].trim());
    }
}
