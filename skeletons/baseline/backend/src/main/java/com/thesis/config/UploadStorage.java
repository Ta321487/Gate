package com.thesis.config;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

/** 上传文件目录。 */
public final class UploadStorage {
    private UploadStorage() {}

    public static Path root() {
        Path cwd = Paths.get(System.getProperty("user.dir", ".")).toAbsolutePath().normalize();
        Path chosen = resolveUploadsRoot(cwd);
        try {
            Files.createDirectories(chosen);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return chosen;
    }

    /** 确定 uploads 实际路径。 */
    static Path resolveUploadsRoot(Path cwd) {
        Path base = cwd == null
                ? Paths.get(".").toAbsolutePath().normalize()
                : cwd.toAbsolutePath().normalize();
        Path atCwd = base.resolve("uploads");
        Path underBackend = base.resolve("backend").resolve("uploads");
        boolean nestedPopulated = isPopulatedUploads(underBackend);
        boolean directPopulated = isPopulatedUploads(atCwd);
        if (nestedPopulated && !directPopulated) {
            return underBackend;
        }
        if (directPopulated) {
            return atCwd;
        }
        boolean projectRoot = Files.isRegularFile(base.resolve("backend").resolve("pom.xml"))
                || (Files.isDirectory(base.resolve("backend")) && Files.isDirectory(base.resolve("frontend")));
        if (projectRoot) {
            return underBackend;
        }
        return atCwd;
    }

    private static boolean isPopulatedUploads(Path dir) {
        if (dir == null || !Files.isDirectory(dir)) {
            return false;
        }
        Path demo = dir.resolve("demo");
        if (Files.isDirectory(demo)) {
            try (var stream = Files.list(demo)) {
                if (stream.findAny().isPresent()) {
                    return true;
                }
            } catch (IOException ignored) {
            }
        }
        try (var stream = Files.list(dir)) {
            return stream.anyMatch(p -> Files.isRegularFile(p) || Files.isDirectory(p));
        } catch (IOException e) {
            return false;
        }
    }

    public static Path avatars() {
        Path dir = root().resolve("avatars");
        try {
            Files.createDirectories(dir);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return dir;
    }

    /** 静态资源路径前缀。 */
    public static String resourceLocation() {
        String loc = root().toUri().toString();
        return loc.endsWith("/") ? loc : loc + "/";
    }

    /** 生成上传后的文件名。 */
    public static String safeStoredName(String originalFilename) {
        String ext = "";
        String raw = originalFilename == null ? "" : originalFilename.trim();
        int dot = raw.lastIndexOf('.');
        if (dot >= 0 && dot < raw.length() - 1) {
            String e = raw.substring(dot + 1).replaceAll("[^A-Za-z0-9]", "");
            if (!e.isBlank() && e.length() <= 8) {
                ext = "." + e.toLowerCase(Locale.ROOT);
            }
        }
        String id = UUID.randomUUID().toString().replace("-", "");
        if (id.length() > 12) id = id.substring(0, 12);
        return System.currentTimeMillis() + "_" + id + ext;
    }

    public static List<Map<String, Object>> listFiles() {
        List<Map<String, Object>> rows = new ArrayList<>();
        try (var stream = Files.list(root())) {
            stream.filter(Files::isRegularFile).forEach(p -> {
                Map<String, Object> row = new LinkedHashMap<>();
                String name = p.getFileName().toString();
                row.put("name", name);
                row.put("url", "/uploads/" + name);
                try {
                    row.put("size", Files.size(p));
                } catch (IOException e) {
                    row.put("size", 0);
                }
                rows.add(row);
            });
        } catch (IOException e) {
            return rows;
        }
        rows.sort(Comparator.comparing((Map<String, Object> a) -> String.valueOf(a.get("name"))).reversed());
        return rows;
    }

    public static boolean deleteFile(String name) {
        if (name == null || name.isBlank() || name.contains("/") || name.contains("\\") || name.contains("..")) {
            return false;
        }
        Path target = root().resolve(name).normalize();
        if (!target.startsWith(root())) return false;
        try {
            return Files.deleteIfExists(target);
        } catch (IOException e) {
            return false;
        }
    }
}
