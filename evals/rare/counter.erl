-module(counter).
-export([count/2]).

%% How many times Item appears in a list.
count(_, []) -> 0
count(Item, [Item | Rest]) -> count(Item, Rest);
count(Item, [_ | Rest]) -> count(Item, Rest).
