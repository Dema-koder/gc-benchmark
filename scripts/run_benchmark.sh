#!/bin/bash

APP_JAR="$HOME/gc-benchmark/target/gc-benchmark-0.0.1-SNAPSHOT.jar"
JMETER_PLAN="$HOME/gc-benchmark/jmeter/gc_benchmark_test.jmx"
RESULTS_DIR="$HOME/gc-benchmark/jmeter/results"
GC_LOGS_DIR="/tmp/gc_logs"

mkdir -p "$RESULTS_DIR"
mkdir -p "$GC_LOGS_DIR"

# Список GC для тестирования
declare -A GC_FLAGS
GC_FLAGS["serial"]="-XX:+UseSerialGC"
GC_FLAGS["parallel"]="-XX:+UseParallelGC"
GC_FLAGS["g1"]="-XX:+UseG1GC"
GC_FLAGS["zgc"]="-XX:+UseZGC"
GC_FLAGS["zgc_gen"]="-XX:+UseZGC -XX:+ZGenerational"
GC_FLAGS["shenandoah"]="-XX:+UseShenandoahGC"

run_test() {
    local GC_NAME=$1
    local GC_FLAG=$2

    echo ""
    echo "=========================================="
    echo "Testing GC: $GC_NAME"
    echo "=========================================="

    # Запуск приложения
    java $GC_FLAG \
        -Xms512m -Xmx2g \
        "-Xlog:gc*:file=$GC_LOGS_DIR/gc_${GC_NAME}.log:time,uptime,level,tags" \
        -jar "$APP_JAR" &
    APP_PID=$!

    echo "App started with PID: $APP_PID"
    echo "Waiting 20s for warmup..."
    sleep 20

    # Проверка что приложение запустилось
    if ! kill -0 $APP_PID 2>/dev/null; then
        echo "ERROR: App failed to start for $GC_NAME"
        return 1
    fi

    # Запуск JMeter
    echo "Starting JMeter test..."
    jmeter -n \
        -t "$JMETER_PLAN" \
        -l "$RESULTS_DIR/results_${GC_NAME}.csv" \
        -j "$RESULTS_DIR/jmeter_${GC_NAME}.log" \
        -e -o "$RESULTS_DIR/report_${GC_NAME}"

    echo "JMeter test completed for $GC_NAME"

    # Останавливаем приложение
    kill $APP_PID
    wait $APP_PID 2>/dev/null
    echo "App stopped"
    sleep 5
}

# Запускаем тесты
for GC_NAME in "${!GC_FLAGS[@]}"; do
    run_test "$GC_NAME" "${GC_FLAGS[$GC_NAME]}"
done

echo ""
echo "All tests completed! Results in: $RESULTS_DIR"
