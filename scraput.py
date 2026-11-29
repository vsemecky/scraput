import hashlib
import os
import socket
import traceback
from pprint import pprint

from termcolor import colored
from PIL import Image, ImageDraw
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import urllib.request
import urllib.error
from bs4 import BeautifulSoup

import glob
import multiprocessing
import random
from PIL import Image
from termcolor import colored
import numpy as np
import shutil


# Global cache directory: $SCRAPUT_CACHE_DIR, or "cache" in the current working directory.
# Created on first use by get_cachefile_name().
global_cache_dir = os.path.abspath(os.environ.get("SCRAPUT_CACHE_DIR") or os.path.join(os.getcwd(), "cache"))
print("Cache dir:", global_cache_dir)

# Set sockets timeout globally
socket.setdefaulttimeout(15)
# Setup headers for urllib.request
opener = urllib.request.build_opener()
opener.addheaders = [('User-agent', 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_9_3) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/35.0.1916.47 Safari/537.36')]
urllib.request.install_opener(opener)


def red(value): return colored(value, 'red')
def redb(value): return colored(value, 'red', attrs=['bold'])
def green(value): return colored(value, 'green')
def yellow(value): return colored(value, 'yellow')
def cyan(value): return colored(value, color='cyan')
def cyanb(value): return colored(value, color='cyan', attrs=['bold'])
def blue(value): return colored(value, 'blue')
def magenta(value): return colored(value, 'magenta')
def whiteb(value): return colored(value, 'white', attrs=['bold'])


# Detect top-left pixel color
def get_background_color(img):
    pixdata = img.load()
    return pixdata[0, 0]


def md5(string):
    return hashlib.md5(string.encode()).hexdigest()


# Return cache file name by url.
# Makes cached directory if not exist
def get_cachefile_name(url):
    parsed_uri = urlparse(url)
    cache_dir = global_cache_dir + "/" + parsed_uri.netloc

    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir, exist_ok=True)

    cache_file = "{}/{}.html".format(cache_dir, hashlib.md5(url.encode()).hexdigest())
    return cache_file


# Download URL and return prepared BeautifulSoup parser
def url_to_soap(url):
    with urllib.request.urlopen(url) as response:
        html = response.read().decode('utf-8')
        soup: BeautifulSoup = BeautifulSoup(html, 'html.parser')
        return soup


# Cached version of url_to_soap
def url_to_soup_cached(url):
    html = file_get_content_cached(url)
    soup: BeautifulSoup = BeautifulSoup(html, 'html.parser')
    return soup


def file_get_content_cached(url):
    cache_file = get_cachefile_name(url)

    # Return data from cache if exist
    if os.path.isfile(cache_file):
        with open(cache_file, 'r') as theFile:
            html = theFile.read()
            print(url, yellow("CACHE"))
            return html

    # Download fresh
    with urllib.request.urlopen(url) as response:
        print(url, green("OK"))
        html = response.read().decode('utf-8')

    # Save to cache
    with open(cache_file, "a") as f:
        f.write(html)
        f.close()

    return html


#
# Downloads file from `url` and save it to `local_file`. Skipping if file already exists
# @todo Skip if exist in any parallel/sister folder (nebo nova funkce exist_in_subfolder(basename, folder)
#
def download_file(url, local_file):
    # Skip if already exists
    if os.path.isfile(local_file):
        print(url, cyan(local_file), yellow("EXIST"))
        return 1

    try:
        urllib.request.urlretrieve(url, local_file)
        print(url, cyan(local_file), green("OK"))
        return 1
    except Exception as e:
        print(red("ERROR"), yellow(e))
        traceback.print_exc()
        return 0


# If image has correct background, return array of brightness
# If not, returns False
def has_correct_background(img, background_config):
    try:
        line_width = background_config['line_width']
        width, height = img.size
        sensor_crops = {
            'top':    img.crop((0, 0, width - 1, line_width)),
            'left':   img.crop((0, 0, line_width, height - 1)),
            'right':  img.crop((width - 1 - line_width, 0, width - 1, height - 1)),
            'bottom': img.crop((0, height - 1 - line_width, width - 1, height - 1)),
        }

        result = {}

        for key, sensor in background_config['sensors'].items():
            brightness_range = range(sensor[0], sensor[1] + 1)
            pixel = sensor_crops[key].resize((1, 1)).load()[0, 0]
            pixel_brightness = int((pixel[0] + pixel[1] + pixel[2]) / 3)  # RGB average
            result[key] = pixel_brightness
            # print(green(key), cyan("pixel_brightness:"), pixel_brightness, cyan("brightness_range:"), brightness_range)

            if pixel_brightness not in brightness_range:
                # print(red("Zamitam:"), cyan(pixel), "\n")
                return False

    except Exception as e:
        print(red(Exception), e.args, e)
        return False

    print(green(key), result)
    return result


# Stáhne sitemap index a vrátí pole url nalezených sitemap
def get_sitemaps_from_sitemap_index(sitemap_index_url):
    xml = file_get_content_cached(sitemap_index_url)
    root = ET.fromstring(xml)
    result = []
    for loc in root.findall('.//ns:loc', namespaces=dict(ns='http://www.sitemaps.org/schemas/sitemap/0.9')):
        result.append(loc.text)
    return result


# Stáhne sitemapu a vytahne z ni vsechny <loc>url</loc>
# BTW: funkce get_sitemaps_from_sitemap_index() dela vlastne to same (uplne to same, muzeme ji zrusit)
def get_urls_from_sitemap(sitemap_url):
    xml = file_get_content_cached(sitemap_url)
    root = ET.fromstring(xml)
    result = []
    for loc in root.findall('.//ns:loc', namespaces=dict(ns='http://www.sitemaps.org/schemas/sitemap/0.9')):
        result.append(loc.text)
    return result


# Stáhne sitemapu a vrátí URL všech obrázků, které najde
def get_images_from_sitemap(sitemap_url):
    xml = file_get_content_cached(sitemap_url)
    root = ET.fromstring(xml)
    result = []
    for image_loc in root.findall('.//image:loc', namespaces=dict(image='http://www.google.com/schemas/sitemap-image/1.1')):
        image_url = urllib.parse.quote(image_loc.text, safe=":/()")
        result.append(image_url)
    return result


# TADY

def npinfo(a, title="Vector info"):
    print(
        colored(title, "cyan"),
        "Dim:", np.ndim(a),   # number of dimensions
        "Size:", np.size(a),  # number of elements
        "Shape:", a.shape,    # shape
        "Type:", a.dtype       # data type (int, float32...)
    )


def get_image_files(directory: str, recursive: bool = False, limit: int = None):
    """ Return list of all image files in directory. Optionally recursive. @ver 1 """
    files = []
    for ext in ('jpg', 'jpeg', 'png', 'gif', 'webp', 'JPG', 'JPEG', 'PNG', 'GIF', 'WEBP'):
        if recursive:
            files.extend(glob.glob(directory + '/**/*.' + ext, recursive=True))
        else:
            files.extend(glob.glob(directory + '/*.' + ext))

    if limit and len(files) > limit:
        files = random.sample(files, limit)

    return files


def save_grid(grid: dict, file: str = '../grid.jpg', width=224, height=224):
    """
    :param grid:  image grid    { class_name: [img1, img2, img3...], ...}
    :param file:  target file name
    :param width: width of each image (all must have same size)
    :param height: height of each image
    """
    rows = len(grid)
    cols = 0
    for class_name, images in grid.items():
        images_count = len(images)
        if images_count > cols:
            cols = images_count

    # Zkusit novou metodu jak najit
    longest_len = max(map(len, grid.values()))
    print(f"Grid saved: {cols}x{rows}, longest_len={longest_len}, file={file}")

    background = Image.new('RGB', (cols * width, rows * height))

    row = 0
    for class_name, images in grid.items():
        col = 0
        for image in images:
            background.paste(image, (col * width, row * height))
            col += 1
        row += 1

    background.save(file)


def print_config(args):
    for arg in vars(args):
        print("{0:<16} {1:<16}".format(arg, str(getattr(args, arg))))
    print()


def print_config_dict(args):
    for key in args:
        print("{0:<16} {1:<16}".format(key, str(args[key])))
    print()


def copy_or_move(src: str, dst: str, move: bool = False):
    """ Move or copy file from `src` to `dst` """
    if move:
        shutil.move(src, dst)
    else:
        shutil.copy2(src, dst)

def die(message):
    print(red(message))
    exit(1)
