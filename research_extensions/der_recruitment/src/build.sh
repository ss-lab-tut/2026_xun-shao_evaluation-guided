set -eu
g++ -std=c++17 -O3 -shared -fPIC budget.cpp -o extended.so
g++ -std=c++17 -O3 -shared -fPIC partition.cpp -o partition.so
