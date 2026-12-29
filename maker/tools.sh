#!/bin/bash
# Everything the last step needs on a fresh cloud machine: ffmpeg, Chrome driver, MuseTalk 1.5 for the lips. tools.sh lips = with MuseTalk
set -eo pipefail
sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg >/dev/null 2>&1
if [ "$1" != lips ]; then pip install -q playwright pillow numpy==1.26.4 opencv-python-headless==4.10.0.84; exit; fi
git clone -q https://github.com/TMElyralab/MuseTalk mt; git -C mt checkout -q 0a89dec45a0192b824e3cf4daf96c239440c5ed8
mkdir -p mt/models/{musetalkV15,sd-vae,whisper}; H=https://huggingface.co
g(){ curl -sfL --retry 4 -o mt/models/$1 $H/$2; }
P=(); g musetalkV15/unet.pth TMElyralab/MuseTalk/resolve/main/musetalkV15/unet.pth & P+=($!); g musetalkV15/musetalk.json TMElyralab/MuseTalk/resolve/main/musetalkV15/musetalk.json & P+=($!)
g sd-vae/config.json stabilityai/sd-vae-ft-mse/resolve/main/config.json & P+=($!); g sd-vae/diffusion_pytorch_model.bin stabilityai/sd-vae-ft-mse/resolve/main/diffusion_pytorch_model.bin & P+=($!)
for f in config.json preprocessor_config.json pytorch_model.bin; do g whisper/$f openai/whisper-tiny/resolve/main/$f & P+=($!); done
pip install -q torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cpu
pip install -q diffusers==0.30.2 transformers==4.39.2 accelerate==0.28.0 einops==0.8.2 librosa==0.11.0 mediapipe==0.10.21 numpy==1.26.4 omegaconf huggingface_hub==0.24.7 playwright pillow
for p in ${P[@]}; do wait $p; done; google-chrome --version
