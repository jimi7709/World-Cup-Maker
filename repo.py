import random
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import func
from db import get_db, SessionLocal
from datetime import datetime

# Models are actually tables defined in schema.sql, but we need ORM mappings or just use raw SQL/Table reflection.
# For simplicity in this specific task and to ensure schema.sql is the source of truth,
# we will use SQLAlchemy Core/ORM with reflected tables or explicitly defined simple models matching schema.
# Given requirements, I'll use explicit models to match schema.sql for better code management.

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from db import Base

class Worldcup(Base):
    __tablename__ = "worldcups"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    thumbnail_path = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    items = relationship("Item", back_populates="worldcup")

class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    worldcup_id = Column(Integer, ForeignKey("worldcups.id"))
    name = Column(String(255), nullable=False)
    description = Column(Text)
    image_path = Column(String(255))
    
    worldcup = relationship("Worldcup", back_populates="items")

class GameSession(Base):
    __tablename__ = "game_sessions"
    id = Column(String(36), primary_key=True)
    worldcup_id = Column(Integer, ForeignKey("worldcups.id"))
    total_rounds = Column(Integer)
    current_round_users = Column(Integer) # e.g. 16, 8, 4, 2
    status = Column(Enum('PLAYING', 'FINISHED'), default='PLAYING')
    winner_id = Column(Integer, ForeignKey("items.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    matches = relationship("MatchHistory", back_populates="game")

class MatchHistory(Base):
    __tablename__ = "match_history"
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String(36), ForeignKey("game_sessions.id"))
    round_no = Column(Integer) # 16, 8, 4, 2
    match_seq = Column(Integer)
    left_item_id = Column(Integer, ForeignKey("items.id"))
    right_item_id = Column(Integer, ForeignKey("items.id"))
    winner_item_id = Column(Integer, ForeignKey("items.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    game = relationship("GameSession", back_populates="matches")

class Comment(Base):
    __tablename__ = "comments"
    id = Column(Integer, primary_key=True, index=True)
    game_id = Column(String(36), ForeignKey("game_sessions.id"), nullable=True)
    worldcup_id = Column(Integer, ForeignKey("worldcups.id"))
    winner_id = Column(Integer, ForeignKey("items.id"))
    nickname = Column(String(20), default='익명')
    content = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)


# --- Repository Functions ---

def create_worldcup(db: Session, title, description, thumbnail_path):
    wc = Worldcup(title=title, description=description, thumbnail_path=thumbnail_path)
    db.add(wc)
    db.commit()
    db.refresh(wc)
    return wc

def add_item(db: Session, worldcup_id, name, description, image_path):
    item = Item(worldcup_id=worldcup_id, name=name, description=description, image_path=image_path)
    db.add(item)
    db.commit()
    return item

def update_item(db: Session, item_id: int, name: str):
    item = db.query(Item).filter(Item.id == item_id).first()
    if item:
        item.name = name
        db.commit()
        return item
    return None

def update_worldcup_thumbnail(db: Session, worldcup_id: int, thumbnail_path: str):
    wc = db.query(Worldcup).filter(Worldcup.id == worldcup_id).first()
    if wc:
        wc.thumbnail_path = thumbnail_path
        db.commit()
        return wc
    return None

def get_worldcups(db: Session):
    return db.query(Worldcup).all()

def get_worldcup(db: Session, worldcup_id: int):
    return db.query(Worldcup).filter(Worldcup.id == worldcup_id).first()

def get_items(db: Session, worldcup_id: int):
    return db.query(Item).filter(Item.worldcup_id == worldcup_id).all()

def start_game(db: Session, worldcup_id: int, round_count: int):
    # 1. Fetch items
    items = get_items(db, worldcup_id)
    if len(items) < round_count:
        raise ValueError("Not enough items for this round count")
    
    # 2. Select random items if needed
    selected_items = random.sample(items, round_count) if len(items) > round_count else items
    random.shuffle(selected_items) # Shuffle for random matchmaking
    
    # 3. Create Game Session
    game_id = str(uuid.uuid4())
    game = GameSession(
        id=game_id, 
        worldcup_id=worldcup_id, 
        total_rounds=round_count, 
        current_round_users=round_count,
        status='PLAYING'
    )
    db.add(game)
    
    # 4. Create Matches for the first round (e.g. Round of 16)
    # Pair items: (0,1), (2,3), ...
    for i in range(0, len(selected_items), 2):
        left = selected_items[i]
        right = selected_items[i+1]
        match = MatchHistory(
            game_id=game_id,
            round_no=round_count,
            match_seq=(i // 2) + 1,
            left_item_id=left.id,
            right_item_id=right.id,
            winner_item_id=None # Undecided
        )
        db.add(match)
    
    db.commit()
    return game_id

def get_game(db: Session, game_id: str):
    return db.query(GameSession).filter(GameSession.id == game_id).first()

def get_current_match(db: Session, game_id: str):
    # Find the first match in current round that has no winner
    game = get_game(db, game_id)
    if not game or game.status == 'FINISHED':
        return None
    
    current_round = game.current_round_users
    
    match = db.query(MatchHistory).filter(
        MatchHistory.game_id == game_id,
        MatchHistory.round_no == current_round,
        MatchHistory.winner_item_id == None
    ).order_by(MatchHistory.match_seq).first()
    
    return match

def process_match_result(db: Session, game_id: str, match_id: int, winner_item_id: int):
    match = db.query(MatchHistory).filter(MatchHistory.id == match_id).first()
    if not match or match.winner_item_id is not None:
        return # Already processed or invalid
    
    match.winner_item_id = winner_item_id
    db.commit()
    
    # Check if round is complete
    game = get_game(db, game_id)
    current_round = game.current_round_users
    
    pending_matches = db.query(MatchHistory).filter(
        MatchHistory.game_id == game_id,
        MatchHistory.round_no == current_round,
        MatchHistory.winner_item_id == None
    ).count()
    
    if pending_matches == 0:
        # Round Complete!
        # Get winners of this round
        round_matches = db.query(MatchHistory).filter(
            MatchHistory.game_id == game_id,
            MatchHistory.round_no == current_round
        ).order_by(MatchHistory.match_seq).all()
        
        winners = [m.winner_item_id for m in round_matches]
        
        if len(winners) == 1:
            # Game Finished
            game.status = 'FINISHED'
            game.winner_id = winners[0]
            game.current_round_users = 1 # Just to mark end
        else:
            # Generate Next Round
            next_round = current_round // 2
            game.current_round_users = next_round
            
            # Create matches for next round
            # winners list is already ordered by match_seq of previous round
            # So match 1 winner vs match 2 winner, etc.
            for i in range(0, len(winners), 2):
                match = MatchHistory(
                    game_id=game_id,
                    round_no=next_round,
                    match_seq=(i // 2) + 1,
                    left_item_id=winners[i],
                    right_item_id=winners[i+1],
                    winner_item_id=None
                )
                db.add(match)
        
        db.commit()

def add_comment(db: Session, game_id, worldcup_id, winner_id, nickname, content):
    comment = Comment(
        game_id=game_id,
        worldcup_id=worldcup_id,
        winner_id=winner_id,
        nickname=nickname,
        content=content
    )
    db.add(comment)
    db.commit()
    return comment

def get_comments(db: Session, worldcup_id: int, limit=10):
    return db.query(Comment).filter(Comment.worldcup_id == worldcup_id).order_by(Comment.created_at.desc()).limit(limit).all()

from sqlalchemy import text

def get_ranking(db: Session, worldcup_id: int):
    # This needs complex aggregation as per requirements.
    # Rules:
    # total_games = count(game_sessions where status='FINISHED')
    # win_count = count(game_sessions where winner_id = item.id)
    # match_count = count(match_history where left=item or right=item)
    # victory_count = count(match_history where winner=item)
    
    # We will do this via raw SQL for efficiency and correctness given the grouped nature
    # Note: The above SQL is a bit simplistic and might be slow with subqueries in select list for large data,
    # but strictly following the definitions:
    
    # Let's refine the SQL to be more accurate with joins if possible, or stick to simple valid SQL.
    # Total games of the worldcup is a constant for the denominator.
    
    total_games_sql = text("SELECT COUNT(*) FROM game_sessions WHERE worldcup_id = :wc_id AND status = 'FINISHED'")
    total_games = db.execute(total_games_sql, {"wc_id": worldcup_id}).scalar()
    
    # We can iterate items and calculate, or use a better query.
    # Let's use a query that aggregates match history and game wins.
    
    query = text("""
    SELECT 
        i.id, i.name, i.image_path,
        COALESCE(sub_win.win_count, 0) as win_count,
        COALESCE(sub_match.victory_count, 0) as victory_count,
        COALESCE(sub_match.match_count, 0) as match_count
    FROM items i
    LEFT JOIN (
        SELECT winner_id, COUNT(*) as win_count 
        FROM game_sessions 
        WHERE worldcup_id = :wc_id AND status='FINISHED' 
        GROUP BY winner_id
    ) sub_win ON i.id = sub_win.winner_id
    LEFT JOIN (
        SELECT item_id, 
               SUM(is_win) as victory_count, 
               COUNT(*) as match_count 
        FROM (
            SELECT left_item_id as item_id, (CASE WHEN winner_item_id = left_item_id THEN 1 ELSE 0 END) as is_win FROM match_history WHERE game_id IN (SELECT id FROM game_sessions WHERE worldcup_id=:wc_id)
            UNION ALL
            SELECT right_item_id as item_id, (CASE WHEN winner_item_id = right_item_id THEN 1 ELSE 0 END) as is_win FROM match_history WHERE game_id IN (SELECT id FROM game_sessions WHERE worldcup_id=:wc_id)
        ) raw_matches
        GROUP BY item_id
    ) sub_match ON i.id = sub_match.item_id
    WHERE i.worldcup_id = :wc_id
    ORDER BY win_count DESC, victory_count DESC
    """)
    
    result = db.execute(query, {"wc_id": worldcup_id}).fetchall()
    
    ranking_data = []
    for row in result:
        # id, name, image, win_count, victory_count, match_count
        id, name, image, win_count, victory_count, match_count = row[0], row[1], row[2], row[3], row[4], row[5]
        
        win_ratio = (win_count / total_games * 100) if total_games > 0 else 0
        win_rate = (victory_count / match_count * 100) if match_count > 0 else 0
        
        ranking_data.append({
            "id": id,
            "name": name,
            "image_path": image,
            "win_count": win_count,
            "victory_count": victory_count,
            "match_count": match_count,
            "win_ratio": win_ratio,
            "win_rate": win_rate
        })
        
    return ranking_data, total_games

def delete_worldcup(db: Session, worldcup_id: int):
    # Delete dependent data manually to ensure cleanup if cascades aren't set up in DB
    
    # 1. Comments
    db.query(Comment).filter(Comment.worldcup_id == worldcup_id).delete()
    
    # 2. MatchHistory (need to find games first)
    # Find all games for this worldcup
    games_query = db.query(GameSession.id).filter(GameSession.worldcup_id == worldcup_id)
    # Delete matches for these games
    db.query(MatchHistory).filter(MatchHistory.game_id.in_(games_query)).delete(synchronize_session=False)
    
    # 3. GameSessions
    db.query(GameSession).filter(GameSession.worldcup_id == worldcup_id).delete(synchronize_session=False)
    
    # 4. Items
    # Note: Images are not deleted from filesystem in this implementation, 
    # to avoid potential issues (or can be done via utils if needed, but safe to leave files for now or as future enhancement)
    db.query(Item).filter(Item.worldcup_id == worldcup_id).delete()
    
    # 5. Worldcup
    db.query(Worldcup).filter(Worldcup.id == worldcup_id).delete()
    
    db.commit()
