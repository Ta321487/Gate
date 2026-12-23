package com.thesis.controller;

import com.thesis.common.AdminAuth;
import com.thesis.common.BizException;
import com.thesis.common.ErrorCode;
import com.thesis.common.R;
import com.thesis.service.ExamStore;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

import java.util.LinkedHashMap;
/**
 * 在线考试 API：管理端录题组卷；用户开考作答与成绩。
 */
@RestController
@RequestMapping("/api/exam")
public class ExamController {

    private static void requireExam() {
        if (!ExamStore.ready()) {
            throw new BizException(ErrorCode.NOT_FOUND, "未开通考试功能");
        }
    }

    // --- admin questions ---

    @GetMapping("/admin/questions")
    public R<Map<String, Object>> adminQuestions(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) Long subjectId,
            HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        return R.ok(ExamStore.pageQuestionsAdmin(page, size, subjectId));
    }

    @PostMapping("/admin/questions")
    public R<Map<String, Object>> adminCreateQuestion(
            @RequestBody Map<String, Object> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            return R.ok(ExamStore.createQuestion(body == null ? Map.of() : body));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @PutMapping("/admin/questions/{id}")
    public R<Map<String, Object>> adminUpdateQuestion(
            @PathVariable long id, @RequestBody Map<String, Object> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            return R.ok(ExamStore.updateQuestion(id, body == null ? Map.of() : body));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @DeleteMapping("/admin/questions/{id}")
    public R<Void> adminDeleteQuestion(@PathVariable long id, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            if (!ExamStore.deleteQuestion(id)) {
                throw new BizException(ErrorCode.NOT_FOUND, "题目不存在");
            }
            return R.ok(null);
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    // --- admin papers ---

    @GetMapping("/admin/papers")
    public R<Map<String, Object>> adminPapers(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        return R.ok(ExamStore.pagePapersAdmin(page, size));
    }

    @PostMapping("/admin/papers")
    public R<Map<String, Object>> adminCreatePaper(
            @RequestBody Map<String, Object> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            return R.ok(ExamStore.createPaper(body == null ? Map.of() : body));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @PutMapping("/admin/papers/{id}")
    public R<Map<String, Object>> adminUpdatePaper(
            @PathVariable long id, @RequestBody Map<String, Object> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            return R.ok(ExamStore.updatePaper(id, body == null ? Map.of() : body));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @DeleteMapping("/admin/papers/{id}")
    public R<Void> adminDeletePaper(@PathVariable long id, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            if (!ExamStore.deletePaper(id)) {
                throw new BizException(ErrorCode.NOT_FOUND, "试卷不存在");
            }
            return R.ok(null);
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/admin/papers/{id}/questions")
    public R<List<Map<String, Object>>> adminPaperQuestions(@PathVariable long id, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        return R.ok(ExamStore.listPaperQuestionsAdmin(id));
    }

    @PutMapping("/admin/papers/{id}/questions")
    public R<Void> adminSetPaperQuestions(
            @PathVariable long id, @RequestBody List<Map<String, Object>> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            ExamStore.setPaperQuestions(id, body);
            return R.ok(null);
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/admin/attempts")
    public R<Map<String, Object>> adminAttempts(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) Long paperId,
            HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        return R.ok(ExamStore.pageAttemptsAdmin(page, size, paperId));
    }

    // --- user papers & attempts ---

    @GetMapping("/papers")
    public R<List<Map<String, Object>>> listPapers(HttpSession session) {
        requireExam();
        AdminAuth.requireLogin(session);
        return R.ok(ExamStore.listPublishedPapers());
    }

    @PostMapping("/papers/{paperId}/start")
    public R<Map<String, Object>> start(
            @PathVariable long paperId,
            @RequestBody(required = false) Map<String, String> body,
            HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        String mode = body == null ? "exam" : body.getOrDefault("mode", "exam");
        String entryCode = body == null ? null : body.get("entryCode");
        if (entryCode == null && body != null) entryCode = body.get("entry_code");
        try {
            return R.ok(ExamStore.startAttempt(uid, paperId, mode, entryCode));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @PostMapping("/attempts/{attemptId}/blur")
    public R<Map<String, Object>> blur(
            @PathVariable long attemptId, HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        try {
            return R.ok(ExamStore.recordBlur(attemptId, uid));
        } catch (IllegalArgumentException e) {
            throw new BizException(ErrorCode.NOT_FOUND, e.getMessage());
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.FORBIDDEN, e.getMessage());
        }
    }

    @GetMapping("/attempts/{attemptId}/questions")
    public R<Map<String, Object>> attemptQuestions(
            @PathVariable long attemptId, HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        try {
            Map<String, Object> attempt = ExamStore.getAttempt(attemptId);
            if (attempt == null) throw new BizException(ErrorCode.NOT_FOUND, "答卷不存在");
            String st = String.valueOf(attempt.get("status"));
            boolean closed = "submitted".equals(st) || "reviewing".equals(st);
            List<Map<String, Object>> questions = ExamStore.listAttemptQuestions(attemptId, uid, closed);
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("attempt", attempt);
            out.put("questions", questions);
            int durationMin = 0;
            Object paperId = attempt.get("paperId");
            if (paperId != null) {
                Map<String, Object> paper = ExamStore.getPaper(((Number) paperId).longValue());
                if (paper != null) {
                    if (paper.get("durationMin") != null) {
                        durationMin = ((Number) paper.get("durationMin")).intValue();
                    }
                    out.put("passScore", paper.get("passScore"));
                    out.put("shuffleOptions", paper.get("shuffleOptions"));
                }
            }
            out.put("durationMin", durationMin);
            return R.ok(out);
        } catch (IllegalArgumentException e) {
            throw new BizException(ErrorCode.NOT_FOUND, e.getMessage());
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.FORBIDDEN, e.getMessage());
        }
    }

    @PostMapping("/attempts/{attemptId}/submit")
    public R<Map<String, Object>> submit(
            @PathVariable long attemptId,
            @RequestBody Map<String, Object> body,
            HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> answers = body == null
                ? List.of()
                : (List<Map<String, Object>>) body.get("answers");
        try {
            return R.ok(ExamStore.submitAttempt(attemptId, uid, answers));
        } catch (IllegalArgumentException e) {
            throw new BizException(ErrorCode.NOT_FOUND, e.getMessage());
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/attempts/mine")
    public R<Map<String, Object>> myAttempts(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        return R.ok(ExamStore.pageMyAttempts(uid, page, size));
    }

    @GetMapping("/admin/review")
    public R<List<Map<String, Object>>> reviewQueue(HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        return R.ok(ExamStore.listReviewQueue());
    }

    @GetMapping("/admin/review/{attemptId}")
    public R<List<Map<String, Object>>> reviewDetail(@PathVariable long attemptId, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            return R.ok(ExamStore.reviewDetail(attemptId));
        } catch (IllegalArgumentException e) {
            throw new BizException(ErrorCode.NOT_FOUND, e.getMessage());
        }
    }

    @PostMapping("/admin/review/{attemptId}/mark")
    public R<Map<String, Object>> mark(
            @PathVariable long attemptId,
            @RequestBody Map<String, Object> body,
            HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        Object qid = body == null ? null : (body.get("questionId") != null ? body.get("questionId") : body.get("question_id"));
        Object sc = body == null ? null : body.get("score");
        if (qid == null || sc == null) {
            throw new BizException(ErrorCode.BAD_REQUEST, "请填写题目与分数");
        }
        try {
            long questionId = Long.parseLong(String.valueOf(qid));
            int score = Integer.parseInt(String.valueOf(sc));
            return R.ok(ExamStore.markSubjective(attemptId, questionId, score));
        } catch (NumberFormatException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, "题目或分数格式不对");
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/papers/{paperId}/rank")
    public R<Map<String, Object>> rank(
            @PathVariable long paperId,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            HttpSession session) {
        requireExam();
        AdminAuth.requireLogin(session);
        try {
            return R.ok(ExamStore.pageRank(paperId, page, size));
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/wrongbook")
    public R<Map<String, Object>> wrongbook(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "10") int size,
            HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        try {
            return R.ok(ExamStore.pageWrongbook(uid, page, size));
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @DeleteMapping("/wrongbook/{id}")
    public R<Void> deleteWrongbook(@PathVariable long id, HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        try {
            if (!ExamStore.deleteWrongbook(uid, id)) {
                throw new BizException(ErrorCode.NOT_FOUND, "记录不存在");
            }
            return R.ok(null);
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    // --

    @GetMapping("/wrongbook/export")
    public void exportWrongbook(HttpSession session, HttpServletResponse response) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        try {
            String csv = ExamStore.exportWrongbookCsv(uid);
            writeCsv(response, "exam_wrongbook.csv", csv);
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        } catch (Exception e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/admin/questions/import-template")
    public void questionImportTemplate(HttpSession session, HttpServletResponse response) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            writeCsv(response, "exam_questions_template.csv", ExamStore.questionImportTemplate());
        } catch (Exception e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @PostMapping("/admin/questions/import")
    public R<Map<String, Object>> importQuestions(
            @RequestBody Map<String, Object> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            String text = body == null ? "" : String.valueOf(body.getOrDefault("csv", body.getOrDefault("text", "")));
            return R.ok(ExamStore.importQuestionsCsv(text));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @PostMapping("/admin/papers/{id}/random-draw")
    public R<Map<String, Object>> randomDraw(
            @PathVariable long id,
            @RequestBody(required = false) Map<String, Object> body,
            HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            int count = 10;
            String type = null;
            if (body != null) {
                if (body.get("count") != null) count = Integer.parseInt(String.valueOf(body.get("count")));
                if (body.get("type") != null) type = String.valueOf(body.get("type"));
            }
            return R.ok(ExamStore.randomDrawToPaper(id, count, type));
        } catch (NumberFormatException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, "数量格式不对");
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/admin/scores/import-template")
    public void scoreImportTemplate(HttpSession session, HttpServletResponse response) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            writeCsv(response, "exam_scores_template.csv", ExamStore.scoreImportTemplate());
        } catch (Exception e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @PostMapping("/admin/scores/import")
    public R<Map<String, Object>> importScores(
            @RequestBody Map<String, Object> body, HttpSession session) {
        requireExam();
        AdminAuth.requireAdmin(session);
        try {
            String text = body == null ? "" : String.valueOf(body.getOrDefault("csv", body.getOrDefault("text", "")));
            return R.ok(ExamStore.importScoresCsv(text));
        } catch (IllegalArgumentException | IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    @GetMapping("/attempts/{attemptId}/certificate")
    public R<Map<String, Object>> certificate(
            @PathVariable long attemptId, HttpSession session) {
        requireExam();
        String uid = AdminAuth.requireLogin(session);
        try {
            return R.ok(ExamStore.certificatePayload(attemptId, uid));
        } catch (IllegalArgumentException e) {
            throw new BizException(ErrorCode.NOT_FOUND, e.getMessage());
        } catch (IllegalStateException e) {
            throw new BizException(ErrorCode.BAD_REQUEST, e.getMessage());
        }
    }

    private static void writeCsv(HttpServletResponse response, String filename, String csv) throws Exception {
        response.setCharacterEncoding(StandardCharsets.UTF_8.name());
        response.setContentType("text/csv;charset=UTF-8");
        response.setHeader("Content-Disposition", "attachment; filename=" + filename);
        response.getOutputStream().write(new byte[] {(byte) 0xEF, (byte) 0xBB, (byte) 0xBF});
        response.getOutputStream().write(csv.getBytes(StandardCharsets.UTF_8));
    }
}
