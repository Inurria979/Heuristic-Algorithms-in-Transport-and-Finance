"""Transformer encoder and attention decoder of spec F5."""

import math

import torch
from torch import nn
from torch.nn import functional as F

D, HEADS, LAYERS, FF, CLIP = 128, 8, 3, 512, 10.0


def split_heads(x):
    """(B, S, D) -> (B, HEADS, S, D / HEADS)."""
    return x.unflatten(-1, (HEADS, D // HEADS)).transpose(1, 2)


class EncoderLayer(nn.Module):
    """Self-attention and feed-forward blocks, each with a skip connection and batch norm."""

    def __init__(self):
        super().__init__()
        self.attention = nn.MultiheadAttention(D, HEADS, bias=False, batch_first=True)
        self.ff = nn.Sequential(nn.Linear(D, FF), nn.ReLU(), nn.Linear(FF, D))
        self.norm1 = nn.BatchNorm1d(D)
        self.norm2 = nn.BatchNorm1d(D)

    def forward(self, h):
        """Transform the (B, S, D) sequence."""
        h = h + self.attention(h, h, h, need_weights=False)[0]
        h = self.norm1(h.transpose(1, 2)).transpose(1, 2)
        h = h + self.ff(h)
        return self.norm2(h.transpose(1, 2)).transpose(1, 2)


class Model(nn.Module):
    """Encode a map once, then give the action probabilities at every construction step."""

    def __init__(self):
        super().__init__()
        self.embed_node = nn.Linear(3, D)
        self.embed_depot = nn.Linear(2, D)
        self.embed_vehicle = nn.Linear(5, D)
        self.layers = nn.Sequential(*(EncoderLayer() for _ in range(LAYERS)))
        self.query = nn.Linear(4 * D + 2, D, bias=False)
        self.key = nn.Linear(D, D, bias=False)
        self.value = nn.Linear(D, D, bias=False)
        self.out = nn.Linear(D, D, bias=False)
        self.score_key = nn.Linear(D, D, bias=False)

    def encode(self, inst):
        """Encode the sequence start, nodes, end, vehicles and cache what the decoder reuses."""
        coords, prizes = inst["coords"].float(), inst["prizes"].float()
        N = prizes.shape[1]
        start = self.embed_depot(coords[:, :1])
        nodes = self.embed_node(torch.cat([coords[:, 1:-1], prizes[:, 1:-1, None]], -1))
        end = self.embed_depot(coords[:, -1:])
        vehicle = torch.cat([coords[:, 0], coords[:, -1], inst["dmax"].float()[:, None]], -1)
        vehicles = self.embed_vehicle(vehicle)[:, None].expand(-1, inst["m"], -1)
        E = self.layers(torch.cat([start, nodes, end, vehicles], 1))
        actions = E[:, :N]
        return {"E": E, "mean": E.mean(1), "key": split_heads(self.key(actions)),
                "value": split_heads(self.value(actions)), "score_key": self.score_key(actions)}

    def decode(self, cache, cur, closed, left, mask):
        """Log-probability of each action for the (B, R) trajectories; -inf where infeasible."""
        E = cache["E"]
        B, R, N = mask.shape
        m = E.shape[1] - N
        batch = torch.arange(B, device=E.device)[:, None]
        context = torch.cat([cache["mean"][:, None].expand(-1, R, -1),
                             E[batch, cur],
                             E[:, N - 1, None].expand(-1, R, -1),
                             E[batch, N + closed.clamp(max=m - 1)],  # current vehicle
                             left[..., None].float(),
                             (m - closed)[..., None] / m], -1)  # vehicles left, this one included
        glimpse = F.scaled_dot_product_attention(split_heads(self.query(context)), cache["key"],
                                                 cache["value"], attn_mask=mask[:, None])
        q = self.out(glimpse.transpose(1, 2).flatten(2))
        scores = CLIP * torch.tanh(q @ cache["score_key"].transpose(1, 2) / math.sqrt(D))
        return scores.masked_fill(~mask, -math.inf).log_softmax(-1)
