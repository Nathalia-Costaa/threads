import os
import requests
import threading
import time
import shutil


def clear_folder(folder):
    if os.path.exists(folder):
        shutil.rmtree(folder)
    os.makedirs(folder, exist_ok=True)


def download_image(url, folder):
    try:
        response = requests.get(url, timeout=10, stream=True)
        if "image" not in response.headers.get("Content-Type", ""):
            return
        filename = os.path.join(folder, url.split("/")[-1].split("?")[0])
        with open(filename, "wb") as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
    except:
        pass


def download_all(urls, folder, use_threads=True):
    start_time = time.time()

    if use_threads:
        threads = []
        for url in urls:
            t = threading.Thread(target=download_image, args=(url, folder))
            t.start()
            threads.append(t)
        for t in threads:
            t.join()
    else:
        for url in urls:
            download_image(url, folder)

    elapsed_s = time.time() - start_time
    print(f"{'Threaded' if use_threads else 'Sequential'} execution time: {elapsed_s:.2f} seconds")


def main():
    folder = "downloads"
    clear_folder(folder)

    with open("links.txt", "r") as file:
        urls = [line.strip() for line in file if line.strip()]

    download_all(urls, folder, use_threads=True)
    clear_folder(folder)
    download_all(urls, folder, use_threads=False)


if __name__ == "__main__":
    main()
