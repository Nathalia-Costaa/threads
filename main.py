import os
import requests
import threading
import time
import shutil
from math import floor
import sys

print_lock = threading.Lock()


def clear_folder(folder):
    if os.path.exists(folder):
        shutil.rmtree(folder)
    os.makedirs(folder, exist_ok=True)


def update_progress(progress_dict, index, percent):
    if print_lock.acquire(blocking=False):
        try:
            progress_dict[index] = percent
        finally:
            print_lock.release()
    else:
        pass


def download_image(url, folder, index, progress_dict):
    try:
        response = requests.get(url, timeout=10, stream=True)
        if "image" not in response.headers.get("Content-Type", ""):
            update_progress(progress_dict, index, 100)
            return

        content_type = response.headers.get("Content-Type", "")
        extension = ".jpg" if "jpeg" in content_type else ".png" if "png" in content_type else ".jpg"
        filename = os.path.join(folder, f"image_{index+1}{extension}")

        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0

        with open(filename, "wb") as f:
            for chunk in response.iter_content(1024):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    percent = floor((downloaded / total_size) * 100) if total_size else 100
                    update_progress(progress_dict, index, percent)

    except Exception:
        update_progress(progress_dict, index, 100)


def render_progress_bar(percent, length=30):
    filled = int(length * percent // 100)
    return f"[{'#' * filled}{'-' * (length - filled)}] {percent:3d}%"


def monitor(progress_threaded, total_threaded, progress_single, total_single, done_flags):
    while True:
        with print_lock:
            sys.stdout.write("\033[H\033[J")

            print("=== Multi-threaded Download ===")
            for i in range(total_threaded):
                percent = progress_threaded.get(i, 0)
                print(f"Thread {i + 1:02d}: {render_progress_bar(percent)}")

            print("\n=== Single-thread Download ===")
            total_progress = sum(progress_single.get(i, 0) for i in range(total_single))
            overall_percent = total_progress // total_single if total_single else 100
            print(f"Overall: {render_progress_bar(overall_percent)}")

            sys.stdout.flush()

        if done_flags["threaded"] and done_flags["single"]:
            break
        time.sleep(0.25)


def threaded_download(urls, folder, result, progress, done_flags):
    start = time.time()
    threads = []

    for idx, url in enumerate(urls):
        t = threading.Thread(target=download_image, args=(url, folder, idx, progress))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()
    result["threaded"] = time.time() - start
    done_flags["threaded"] = True


def single_download(urls, folder, result, progress, done_flags):
    start = time.time()
    for idx, url in enumerate(urls):
        download_image(url, folder, idx, progress)
    result["single"] = time.time() - start
    done_flags["single"] = True


def main():
    folder1 = "downloads_threaded"
    folder2 = "downloads_single"
    clear_folder(folder1)
    clear_folder(folder2)

    with open("links.txt", "r") as file:
        urls = [line.strip() for line in file if line.strip()]

    results = {}
    progress_threaded = {}
    progress_single = {}
    done_flags = {"threaded": False, "single": False}

    t1 = threading.Thread(target=threaded_download, args=(urls, folder1, results, progress_threaded, done_flags))
    t2 = threading.Thread(target=single_download, args=(urls, folder2, results, progress_single, done_flags))
    t1.start()
    t2.start()

    monitor_thread = threading.Thread(target=monitor,
                                      args=(progress_threaded, len(urls), progress_single, len(urls), done_flags))
    monitor_thread.start()

    t1.join()
    t2.join()
    monitor_thread.join()

    print("\n\n=== Download Report ===")
    print(f"Threaded execution time:     {results['threaded']:.2f} seconds")
    print(f"Single-thread execution time: {results['single']:.2f} seconds")


if __name__ == "__main__":
    main()
