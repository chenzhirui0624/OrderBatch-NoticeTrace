// Independent check: visit every legal successor for each remaining slot budget.
// No rank labels, match chaining, tie repair or saturation cap. Inputs in this
// study have positive 32-bit sizes and total scores well below INT64_MAX.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <tuple>
#include <vector>

using namespace std;
using Amount = int64_t;
struct Cell { Amount price; int count, next; };
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, s, h, digit;
    Amount setup;
    while (cin >> n >> s >> h >> setup >> digit) {
        if(n<0 || n>200000 || h<0 || h>2000000 || s<0 || s>128 || setup<0 || setup>1000000000)
            throw invalid_argument("unsupported test dimensions");
        vector<int> r(n), d(n+1);
        vector<Amount> w(n);
        vector<vector<pair<int, Amount>>> cached(n);
        for(int i=0; i<n; ++i) {
            cin >> r[i] >> w[i];
            if(r[i]<=i || r[i]>n || w[i]<0 || w[i]>10000000000LL) throw invalid_argument("invalid item");
        }
        for(int k=0; k<h; ++k) {
            int i,j;
            Amount fee;
            cin >> i >> j >> fee;
            if(i<0 || i>=n || j<=i || j>r[i] || fee<0) throw invalid_argument("invalid price");
            cached[i].push_back({j,fee});
        }
        if(!cin)throw runtime_error("truncated input");
        // Compute each minimum by scanning successors. Store absolute slot
        // counts d[i]..d[i]+s for suffix i. More slots cannot be reached
        // from a source budget d[0]+s.
        vector<Cell> dp(size_t(n+1)*(s+1),{0,0,-1});
        vector<Amount> fee(n+1,numeric_limits<Amount>::max());
        for(int i=n-1; i>=0; --i) {
            d[i]=1+*min_element(d.begin()+i+1,d.begin()+r[i]+1);
            for(auto f:cached[i])fee[f.first]=min(fee[f.first],f.second);
            for(int cap=d[i];cap<=d[i]+s;++cap) {
                Cell best={numeric_limits<Amount>::max(),n+1,-1};
                Amount miss=setup;
                for(int j=i+1;j<=r[i];++j){
                    miss+=w[j-1];
                    if(d[j]>cap-1)continue;
                    int t=cap-1-d[j];
                    if(t>s)throw logic_error("unreachable budget");
                    const Cell &next=dp[size_t(j)*(s+1)+t];
                    Amount fresh=miss + (digit && j-i>=10 ? 1:0);
                    Amount price=next.price+min(fresh,fee[j]);
                    int count=next.count+1;
                    if(price<best.price || (price==best.price &&
                        (count<best.count || (count==best.count && j>best.next))))
                        best={price,count,j};
                }
                if(best.next<=i)throw logic_error("missing cut");
                dp[size_t(i)*(s+1)+cap-d[i]]=best;
            }
            for(auto f:cached[i])fee[f.first]=numeric_limits<Amount>::max();
        }
        cout<<dp[s].price;
        int slots=d[0]+s;
        for(int at=0;at<n;--slots) {
            int j=dp[size_t(at)*(s+1)+slots-d[at]].next;
            cout<<' '<<j;
            at=j;
        }
        cout<<'\n'<<flush;
    }
}
