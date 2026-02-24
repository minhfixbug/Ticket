module.exports = {
  apps: [{
    name: 'ticket-app',
    script: 'run.py',
    interpreter: 'D:\\ticket\\.venv\\Scripts\\pythonw.exe',
    cwd: 'D:\\ticket',
    watch: false,
    autorestart: true,
    max_restarts: 10
  }]
}
