# Común a los scripts de tools/: elige Waydroid por ADB y falla con un mensaje claro.
export ANDROID_SERIAL="${ANDROID_SERIAL:-192.168.240.112:5555}"
# Gradle 8.11 con Java 17 (con el Java del sistema, 27, avisa de métodos restringidos).
export JAVA_HOME="${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAUNCHER_COMPONENT="com.nexoemulator.launcher/.HomeActivity"
LAUNCHER3_COMPONENT="com.android.launcher3/.uioverrides.QuickstepLauncher"

adb_ready() {
    adb connect "$ANDROID_SERIAL" >/dev/null 2>&1
    if [ "$(adb shell getprop sys.boot_completed </dev/null 2>/dev/null | tr -d '\r')" != 1 ]; then
        echo "Error: Waydroid no responde por ADB en $ANDROID_SERIAL (¿está abierto y terminó de arrancar?)." >&2
        exit 1
    fi
}

current_home() {
    adb shell cmd package resolve-activity -a android.intent.action.MAIN -c android.intent.category.HOME </dev/null \
        | sed -n 's/^ *packageName=//p' | head -1 | tr -d '\r'
}
