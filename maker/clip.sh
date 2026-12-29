#!/bin/bash
# One picture -> one moving clip of 3 seconds, on a machine without a graphics card (about 2 hours).
# Wan2.2 TI2V 5B Turbo (Apache-2.0) through stable-diffusion.cpp (MIT).   clip.sh picture.jpg "what moves" out.mp4 [seed]
set -eo pipefail
H=https://huggingface.co; mkdir -p ~/wan/sd; cd ~/wan
g(){ [ -s $1 ] || curl -sfL --retry 4 -o $1 $2; }
g wan.gguf $H/hum-ma/Wan2.2-TI2V-5B-Turbo-GGUF/resolve/main/Wan2_2-TI2V-5B-Turbo-Q8_0.gguf & a=$!
g t5.gguf $H/city96/umt5-xxl-encoder-gguf/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf & b=$!
g vae.safetensors $H/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors & c=$!
g tiny.safetensors $H/Kijai/WanVideo_comfy/resolve/main/taew2_2.safetensors & d=$!
g sd.zip https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1352-400a530/sd-master-400a530-bin-Linux-Ubuntu-24.04-x86_64.zip
for p in $a $b $c $d; do wait $p; done; unzip -qo sd.zip -d sd; cd - >/dev/null
W=${W:-704}; HH=${HH:-1280}; C=$(find ~/wan/sd -name sd-cli | head -1); chmod +x $C; export LD_LIBRARY_PATH=$(dirname $C)
ffmpeg -v error -y -i "$1" -vf "scale=$W:$HH:force_original_aspect_ratio=increase,crop=$W:$HH" in.png
s=$(date +%s)
$C -M vid_gen --diffusion-model ~/wan/wan.gguf --t5xxl ~/wan/t5.gguf --vae ~/wan/vae.safetensors --tae ~/wan/tiny.safetensors -i in.png \
  -p "$2 Sharp stable faces, high quality 3D animated film." --cfg-scale 1 --steps 4 --sampling-method euler --flow-shift 5 -W $W -H $HH \
  --video-frames 73 --fps 24 --diffusion-fa --mmap -t $(nproc) -s ${4:-7} -v -o out.avi 2>&1 | tr '\r' '\n' | grep --line-buffered -E "completed|s/it|rror" || true
[ -s out.avi ]; ffmpeg -v error -y -i out.avi -c:v libx264 -crf 14 -pix_fmt yuv420p "$3"; echo "CLIP $(( $(date +%s)-s )) s"
