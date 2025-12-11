# Security Policy

## Security Notice

This is a demonstration project for the Tredence AI Engineering internship assignment. **It is not hardened for production use.**

## Known Limitations

1. **Expression Evaluator**: The safe expression evaluator has limited functionality and should not be used with untrusted user input in production without additional sandboxing.

2. **API Authentication**: The current API key authentication is basic and intended for demonstration only. Production deployments should use proper OAuth2/JWT authentication.

3. **Code Execution**: While the engine executes user-provided code through registered handlers, there is no sandboxing. In production, consider using restricted execution environments.

4. **Input Validation**: While basic validation is in place, comprehensive input sanitization should be added for production use.

5. **CORS**: The current CORS policy is permissive (`allow_origins=["*"]`). This should be restricted in production.

6. **SQL Injection**: While using parameterized queries, comprehensive security audits should be performed before production deployment.

## Reporting Security Issues

If you discover a security vulnerability, please report it responsibly. For this demonstration project, security issues can be noted in the assignment review.

## Recommendations for Production

- Implement proper authentication and authorization (OAuth2, RBAC)
- Add rate limiting per user/IP
- Use code sandboxing for user-provided code execution
- Implement comprehensive input validation and sanitization
- Restrict CORS to known origins
- Add security headers (CSP, HSTS, etc.)
- Regular security audits and dependency updates
- Use secrets management for API keys and credentials
- Implement audit logging for sensitive operations

