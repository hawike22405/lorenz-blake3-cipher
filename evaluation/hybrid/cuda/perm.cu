#include <cuda_runtime.h>
#include <stdint.h>
#include <stdio.h>
#include <vector>
__global__ void reorder(const uint8_t *in, const uint32_t *map, uint8_t *out,
                        size_t begin, size_t end, bool inverse) {
    size_t i=begin+blockIdx.x*blockDim.x+threadIdx.x;
    if(i<end) {
        if(inverse) out[map[i]]=in[i];
        else out[i]=in[map[i]];
    }
}
#define CHECK(x) do{cudaError_t e=(x);if(e!=cudaSuccess){fprintf(stderr,"%s: %s\n",#x,cudaGetErrorString(e));return int(e);}}while(0)
struct Workspace {
    uint8_t *in=nullptr,*out=nullptr;
    uint32_t *map=nullptr;
    std::vector<cudaStream_t> streams;
    ~Workspace(){
        for(auto s:streams){cudaStreamSynchronize(s);cudaStreamDestroy(s);}
        if(map) cudaFree(map);
        if(in) cudaFree(in);
        if(out) cudaFree(out);
    }
};
extern "C" int check_device(){
    int n=0;
    CHECK(cudaGetDeviceCount(&n));
    return n>0?0:1;
}
extern "C" int gpu_perm(uint8_t *host,const uint32_t *idx,size_t n,int inverse,int count){
    if(!n || n>268435456 || count<1 || count>4) return -1;
    Workspace w;
    size_t free,total;
    CHECK(cudaMemGetInfo(&free,&total));
    if(free<6*n+(512ull<<20)) return -2;
    CHECK(cudaMalloc(&w.in,n)); CHECK(cudaMalloc(&w.out,n));
    CHECK(cudaMalloc(&w.map,4*n));
    CHECK(cudaMemcpy(w.in,host,n,cudaMemcpyHostToDevice));
    CHECK(cudaMemcpy(w.map,idx,4*n,cudaMemcpyHostToDevice));
    CHECK(cudaDeviceSynchronize());
    for(int j=0;j<count;j++){
        size_t a=n*j/count,b=n*(j+1)/count;
        if(b<=a) continue;
        cudaStream_t stream;
        CHECK(cudaStreamCreateWithFlags(&stream,cudaStreamNonBlocking));
        w.streams.push_back(stream);
        reorder<<<(b-a+255)/256,256,0,stream>>>(w.in,w.map,w.out,a,b,inverse!=0);
        CHECK(cudaGetLastError());
    }
    for(auto s:w.streams) CHECK(cudaStreamSynchronize(s));
    CHECK(cudaMemcpy(host,w.out,n,cudaMemcpyDeviceToHost));
    return 0;
}
