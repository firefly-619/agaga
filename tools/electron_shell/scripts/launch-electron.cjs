const { spawn } = require("node:child_process");
const path = require("node:path");

const electronBinary = require("electron");
const appRoot = path.resolve(__dirname, "..");
const extraArgs = process.argv.slice(2);
const env = { ...process.env };

delete env.ELECTRON_RUN_AS_NODE;

const child = spawn(electronBinary, [".", ...extraArgs], {
  cwd: appRoot,
  stdio: "inherit",
  env,
  windowsHide: false,
});

child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 0);
});
