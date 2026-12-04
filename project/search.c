// C17, POSIX monotonic clock (Linux/Codespaces). Grid index = row*n + col.
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

typedef struct { int cell, g, h, seq; } Node;
typedef struct { Node *a; int size, cap; } Heap;
static const char *names[] = {"BFS","Dijkstra","AStar"};
static void fail(const char *msg){ fprintf(stderr,"%s\n",msg); exit(1); }
static void *alloc(size_t n){ void *p=malloc(n); if(!p)fail("out of memory"); return p; }
static int64_t now(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))fail("timer failed");
    return (int64_t)t.tv_sec*1000000000 + t.tv_nsec;
}
// Dijkstra sets h=0. A* breaks f ties by smaller h, then by insertion order.
static int before(Node a,Node b){
    if(a.g+a.h!=b.g+b.h)return a.g+a.h<b.g+b.h;
    return a.h!=b.h ? a.h<b.h : a.seq<b.seq;
}
static void push(Heap *q,Node x){
    if(q->size==q->cap){q->cap=q->cap?2*q->cap:64;
        Node *p=realloc(q->a,(size_t)q->cap*sizeof(Node));
        if(!p)fail("heap allocation");
        q->a=p;}
    int i=q->size++;
    while(i && before(x,q->a[(i-1)/2])){q->a[i]=q->a[(i-1)/2];i=(i-1)/2;}
    q->a[i]=x;
}
static Node pop(Heap *q){
    Node best=q->a[0],last=q->a[--q->size]; int i=0;
    while(2*i+1<q->size){int j=2*i+1;
        if(j+1<q->size && before(q->a[j+1],q->a[j]))j++;
        if(!before(q->a[j],last))break;
        q->a[i]=q->a[j];i=j;}
    q->a[i]=last;return best;
}
static int manhattan(int i,int n){return 2*(n-1)-i/n-i%n;}
static void search(int alg,const char *map,int n,int rep,const char *trace){
    int total=n*n,goal=total-1,seq=0,head=0,tail=0,expanded=0,found=0;
    Heap heap={0};
    int64_t start=now();
    int *g=alloc(total*sizeof(int)), *parent=alloc(total*sizeof(int));
    unsigned char *seen=calloc(total,1); if(!seen)fail("allocation");
    int *fifo=alg==0?alloc(total*sizeof(int)):NULL;
    for(int i=0;i<total;i++){g[i]=-1;parent[i]=-1;}
    g[0]=0;
    if(alg==0)fifo[tail++]=0;else push(&heap,(Node){0,0,alg==2?manhattan(0,n):0,seq++});
    while(alg==0 ? head<tail : heap.size>0){
        int u;
        if(alg==0)u=fifo[head++];else{
            Node best=pop(&heap);u=best.cell;
            if(best.g!=g[u] || seen[u])continue;
        }
        seen[u]=1;expanded++;
        if(u==goal){found=1;break;}
        int r=u/n,c=u%n;
        int vlist[]={r?u-n:-1,c+1<n?u+1:-1,r+1<n?u+n:-1,c?u-1:-1};
        for(int k=0;k<4;k++){
            int v=vlist[k],ng=g[u]+1;
            if(v<0 || map[v]=='#' || (g[v]>=0 && g[v]<=ng))continue;
            g[v]=ng;parent[v]=u;
            if(alg==0)fifo[tail++]=v;
            else push(&heap,(Node){v,ng,alg==2?manhattan(v,n):0,seq++});
        }
    }
    int64_t elapsed=now()-start;
    // Verify and reconstruct after timing. The closed set counts valid pops, including goal.
    int length=found?g[goal]:-1;
    if(found){int v=goal,steps=0;seen[v]=2;
        while(v!=0){
            int u=parent[v];
            if(u<0 || map[u]=='#' || abs(u/n-v/n)+abs(u%n-v%n)!=1 ||
               g[u]+1!=g[v] || ++steps>total)fail("invalid path");
            seen[u]=2;v=u;
        }
        if(steps!=length)fail("invalid length");
    }
    printf("%d,%s,%d,%d,%d,%.6f\n",rep,names[alg],found,length,expanded,elapsed/1e6);
    if(trace && rep==1){char path[1024];
        if(snprintf(path,sizeof(path),"%s-%s.txt",trace,names[alg])>=(int)sizeof(path))fail("long path");
        FILE *f=fopen(path,"w");if(!f)fail("trace open");
        for(int i=0;i<total;i++){fputc(i==0?'S':i==goal?'G':map[i]=='#'?'#':seen[i]==2?'*':seen[i]?'+':'.',f);
            if(i%n==n-1)fputc('\n',f);}
        fclose(f);
    }
    free(g);free(parent);free(seen);free(fifo);free(heap.a);
}
int main(int argc,char **argv){
    if(argc<3 || argc>4)fail("usage: search.out MAP REPEATS [TRACE_PREFIX]");
    FILE *f=fopen(argv[1],"r");int n;
    if(!f || fscanf(f,"%d",&n)!=1 || n<1 || n>1000)fail("invalid grid size");
    char *map=alloc(n*n);
    for(int i=0;i<n*n;i++)if(fscanf(f," %c",map+i)!=1 || !strchr(".#",map[i]))fail("invalid grid");
    fclose(f);if(map[0]=='#' || map[n*n-1]=='#')fail("blocked endpoint");
    int repeats=atoi(argv[2]);if(repeats<1 || repeats>1000)fail("invalid repeats");
    puts("repeat,algorithm,reachable,length,expanded,time_ms");
    for(int r=0;r<repeats;r++)for(int a=0;a<3;a++)search((a+r)%3,map,n,r+1,argc==4?argv[3]:NULL);
    free(map);return 0;
}
