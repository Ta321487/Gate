package com.thesis.common;

import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.multipart.MaxUploadSizeExceededException;

@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(BizException.class)
    public R<?> handleBiz(BizException e) {
        return R.fail(e.getErrorCode(), ErrorMessages.of(e.getErrorCode(), e.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public R<?> handleValid(MethodArgumentNotValidException e) {
        String msg = e.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(err -> err.getField() + " " + err.getDefaultMessage())
                .orElse(ErrorMessages.of(ErrorCode.BAD_REQUEST, null));
        return R.fail(ErrorCode.BAD_REQUEST, msg);
    }

    @ExceptionHandler(MaxUploadSizeExceededException.class)
    public R<?> handleUploadSize(MaxUploadSizeExceededException e) {
        return R.fail(ErrorCode.BAD_REQUEST, "文件不能超过 10MB");
    }

    @ExceptionHandler(Exception.class)
    public R<?> handleOther(Exception e) {
        String raw = e.getMessage() == null ? "" : e.getMessage();
        // 会话作废时 Tomcat 抛英文 IllegalStateException，勿原文甩给学生可见面
        if (e instanceof IllegalStateException && raw.toLowerCase().contains("session")
                && raw.toLowerCase().contains("invalidat")) {
            return R.fail(ErrorCode.UNAUTHORIZED, "登录已失效，请重新登录");
        }
        return R.fail(ErrorCode.INTERNAL, ErrorMessages.of(ErrorCode.INTERNAL, raw));
    }
}
